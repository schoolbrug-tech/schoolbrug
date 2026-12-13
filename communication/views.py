from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Max, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.models import UserRoleAssignment
from accounts.permissions import can, require_action
from accounts.access import children_for, is_staff, groups_for, students_for_staff
from .push import enqueue
from .models import Message, MessageRecipient, MessageThread

from .access import user_threads

@login_required
def inbox(request):
    archived = request.GET.get('archief') == '1'
    membership = MessageRecipient.objects.filter(thread_id=OuterRef('pk'), user=request.user)
    threads = user_threads(request.user).annotate(
        in_mailbox=Exists(membership.filter(archived=archived)),
        is_unread=Exists(membership.filter(read_at__isnull=True)),
        last_message=Max('berichten__sent_at')).filter(in_mailbox=True).order_by('-urgent','-last_message', '-created_at')
    schoolwide = request.GET.get('schoolbreed') == '1'
    if schoolwide: threads = threads.filter(groep__isnull=True, kind__in=['mededeling','nieuwsbrief'])
    query=request.GET.get('q','').strip()[:150]
    if query:threads=threads.filter(Q(title__icontains=query)|Q(berichten__body__icontains=query)).distinct()
    if request.GET.get('unread')=='1':threads=threads.filter(is_unread=True)
    if request.GET.get('kind') in dict(MessageThread.KIND_CHOICES):threads=threads.filter(kind=request.GET['kind'])
    if request.GET.get('kind')=='kindgesprek':threads=threads.filter(child_conversation=True)
    for key,field in [('child','student_id'),('group','groep_id'),('year','schoolyear_id')]:
        if request.GET.get(key,'').isdigit():threads=threads.filter(**{field:int(request.GET[key])})
    from django.core.paginator import Paginator
    threads=Paginator(threads,30).get_page(request.GET.get('page'))
    params=request.GET.copy();params.pop('page',None)
    from .portal_features import filter_children
    return render(request, 'communication/inbox.html', {'threads': threads, 'archived': archived, 'schoolwide': schoolwide,
        'preserved_filters':params.urlencode(),
        'filter_children':filter_children(request.user),
        'filter_groups':groups_for(request.user),'filter_years':request.user.school.jaren.all(),'query':query,
        'ongelezen': MessageRecipient.objects.filter(user=request.user, thread__in=user_threads(request.user), read_at=None).count()})

@login_required
def thread_detail(request, thread_id):
    thread = get_object_or_404(user_threads(request.user), pk=thread_id)
    if thread.kind=='ouderchat' and not thread.sealed_at:
        from .class_chats import sync_members
        sync_members(thread.class_parent_chat)
    thread.ontvangers.filter(user=request.user).update(read_at=timezone.now(),last_opened_at=timezone.now())
    can_reply = not thread.closed and (not thread.replies_paused or is_staff(request.user)) and (thread.kind in ('bericht', 'chat','ouderchat') or thread.created_by_id == request.user.pk)
    if is_staff(request.user) and not can(request.user,'communicate_personal' if thread.kind=='bericht' else 'communicate_groups'):
        can_reply = False
    from .forms import ReplyForm
    form = ReplyForm(request.POST if request.method == 'POST' else None, request.FILES or None)
    if request.method == 'POST':
        if not can_reply:
            messages.error(request, 'Je kunt op dit moment niet antwoorden in dit gesprek.')
            return redirect('thread_detail', thread_id=thread.pk)
        if form.is_valid():
            with transaction.atomic():
                thread=get_object_or_404(MessageThread.objects.select_for_update(),pk=thread.pk)
                get_object_or_404(user_threads(request.user),pk=thread.pk)
                if thread.closed or thread.sealed_at or (thread.replies_paused and not is_staff(request.user)):
                    messages.error(request,'Dit gesprek is inmiddels afgesloten of gepauzeerd.')
                    return redirect('thread_detail',thread_id=thread.pk)
                bericht = Message.objects.create(thread=thread, sender=request.user, body=form.cleaned_data['body'] or 'Bijlage')
                save_attachments(bericht, form.cleaned_data['file'])
                thread.ontvangers.exclude(user=request.user).update(read_at=None, archived=False)
                enqueue(bericht)
            return redirect('thread_detail', thread_id=thread.pk)
    from .models import MessageReaction
    liked=set(MessageReaction.objects.filter(message__thread=thread,user=request.user).values_list('message_id',flat=True))
    conversation=list(thread.berichten.select_related('sender').prefetch_related('attachments','thanks'))
    for item in conversation:item.viewer_liked=item.pk in liked
    return render(request, 'communication/thread.html', {'thread': thread,
        'berichten': conversation, 'can_reply': can_reply, 'form': form, 'membership': thread.ontvangers.get(user=request.user)})

@login_required
def bericht_sturen(request, student_id):
    student = get_object_or_404(children_for(request.user).filter(groep__in=groups_for(request.user)), pk=student_id)
    assignment = UserRoleAssignment.objects.filter(group=student.groep,
        user__school=request.user.school, user__is_active=True, user__actief=True,
        role__in=['mentor', 'leerkracht']).select_related('user').order_by('role').first()
    if assignment is None:
        messages.error(request, 'Geen leerkracht gevonden voor deze groep.')
        return redirect('inbox')
    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        if not body or len(body) > 20000:
            messages.error(request, 'Vul een bericht in van maximaal 20.000 tekens.')
        else:
            with transaction.atomic():
                # Separate private conversation per initiating guardian and teacher.
                thread = MessageThread.objects.filter(school=request.user.school, kind='bericht',
                    student=student, sealed_at=None, created_by=request.user, ontvangers__user=assignment.user).first()
                if thread is None:
                    thread = MessageThread.objects.create(school=request.user.school, kind='bericht',
                        student=student, created_by=request.user,
                        title=f'Bericht over {student.voornaam} {student.achternaam}')
                if thread.closed or thread.replies_paused:
                    messages.error(request, 'Dit gesprek is gesloten of tijdelijk gepauzeerd.')
                    return redirect('thread_detail', thread_id=thread.pk)
                MessageRecipient.objects.get_or_create(thread=thread, user=request.user)
                MessageRecipient.objects.get_or_create(thread=thread, user=assignment.user)
                bericht = Message.objects.create(thread=thread, sender=request.user, body=body)
                enqueue(bericht)
                thread.ontvangers.exclude(user=request.user).update(read_at=None, archived=False)
                thread.ontvangers.filter(user=request.user).update(read_at=timezone.now())
            return redirect('thread_detail', thread_id=thread.pk)
    return render(request, 'communication/bericht_sturen.html', {'student': student})


@login_required
def opstellen(request):
    from django.core.exceptions import PermissionDenied
    from accounts.access import is_staff
    from accounts.models import AppUser
    from .forms import ComposeForm
    from .models import MediaFile
    if not is_staff(request.user):
        raise PermissionDenied
    if not (can(request.user,'communicate_personal') or can(request.user,'communicate_groups')):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    form = ComposeForm(request.POST or None, request.FILES or None, user=request.user, initial={'kind':request.GET.get('kind','mededeling'), 'group':request.GET.get('groep'),'student':request.GET.get('leerling'),'recipient':request.GET.get('ontvanger')})
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            thread = MessageThread.objects.create(school=request.user.school, groep=data['group'] if data['kind'] in ('mededeling','nieuwsbrief') else None,
                kind=data['kind'], title=data['title'], created_by=request.user,urgent=data['urgent'],requires_confirmation=data['requires_confirmation'],student=data['student'] if data['kind']=='bericht' else None)
            if data['kind'] == 'bericht':
                recipients = [data['recipient']] if data['recipient'] else AppUser.objects.filter(school=request.user.school,is_active=True,actief=True,kinderen__student=data['student']).exclude(pk=request.user.pk).distinct()
            elif data['kind'] == 'chat':
                selected = set(data['recipients'].values_list('pk',flat=True))
                if data['recipient']: selected.add(data['recipient'].pk)
                if data['group']:
                    selected.update(AppUser.objects.filter(school=request.user.school, is_active=True, actief=True, kinderen__student__actief=True, kinderen__student__groep=data['group']).values_list('pk',flat=True))
                selected.discard(request.user.pk)
                recipients = AppUser.objects.filter(pk__in=selected)
            else:
                recipients = AppUser.objects.filter(school=request.user.school, role__in=['ouder', 'verzorger'], is_active=True, actief=True, kinderen__student__actief=True, kinderen__student__school=request.user.school).distinct()
                if data['group']:
                    recipients = recipients.filter(kinderen__student__groep=data['group'], kinderen__student__actief=True).distinct()
                else:
                    recipients = AppUser.objects.filter(school=request.user.school, is_active=True, actief=True).filter(
                        Q(pk__in=recipients.values('pk')) | Q(role__in=['leerkracht','mentor','leiding','beheerder'])).distinct()
            MessageRecipient.objects.bulk_create([MessageRecipient(thread=thread, user=u) for u in recipients])
            MessageRecipient.objects.get_or_create(thread=thread, user=request.user, defaults={'read_at': timezone.now()})
            bericht = Message.objects.create(thread=thread, sender=request.user, body=data['body'])
            enqueue(bericht)
            save_attachments(bericht, data['file'])
        count = thread.ontvangers.exclude(user=request.user).count()
        messages.success(request, f'Bericht geplaatst voor {count} ontvangers. Pushbezorging volgt de meldingsinstellingen.')
        return redirect('thread_detail', thread_id=thread.pk)
    return render(request, 'shared/form.html', {'form': form, 'title': 'Nieuw bericht of mededeling', 'submit_label': 'Bericht publiceren'})

@login_required
def download_media(request, media_id):
    from .models import MediaFile
    from accounts.files import private_response
    media = get_object_or_404(MediaFile.objects.filter(thread__in=user_threads(request.user)).exclude(file=''), pk=media_id)
    from pathlib import Path
    inline = request.GET.get('preview') == '1' and Path(media.file.name).suffix.lower() in ('.jpg','.jpeg','.png','.mp4','.webm')
    return private_response(media.file, inline=inline, filename=media.original_name or None)


@login_required
def push_config(request):
    from django.conf import settings
    from django.http import JsonResponse
    return JsonResponse({'publicKey': settings.WEBPUSH_PUBLIC_KEY})

@login_required
@require_POST
def push_subscription(request):
    import base64
    import json
    from django.http import JsonResponse
    from .push import valid_endpoint
    from .models import PushSubscription
    try:
        data = json.loads(request.body)
        endpoint = data['endpoint']
        keys = data['keys']
        if not valid_endpoint(endpoint): raise ValueError()
        for name, length in [('p256dh', 65), ('auth', 16)]:
            value = keys[name]
            if not isinstance(value, str) or len(value) > 200: raise ValueError()
            if len(base64.urlsafe_b64decode(value + '=' * (-len(value) % 4))) != length: raise ValueError()
        # A browser endpoint cannot be reassigned to another logged-in account implicitly.
        existing = PushSubscription.objects.filter(endpoint=endpoint).first()
        if existing and existing.user_id != request.user.pk:
            return JsonResponse({'error': 'Schakel meldingen eerst uit voor het vorige account.'}, status=409)
        PushSubscription.objects.update_or_create(endpoint=endpoint, user=request.user, defaults={'keys': keys})
    except (KeyError, ValueError, TypeError, AttributeError):
        return JsonResponse({'error': 'Ongeldige pushregistratie.'}, status=400)
    return JsonResponse({'ok': True})

@login_required
@require_POST
def push_unsubscribe(request):
    import json
    from django.http import JsonResponse
    from .models import PushSubscription
    try: endpoint = json.loads(request.body)['endpoint']
    except (ValueError, KeyError, TypeError): return JsonResponse({'error':'Ongeldige registratie.'}, status=400)
    PushSubscription.objects.filter(user=request.user, endpoint=endpoint).delete()
    return JsonResponse({'ok':True})


@login_required
@require_POST
def translate(request, message_id):
    # Reserved for a future release; direct calls must not send message content out.
    from django.http import Http404
    raise Http404('Vertalen is voorlopig uitgeschakeld.')



def save_attachments(message, files):
    from pathlib import Path
    from .models import MediaFile
    for file in files:
        extension = Path(file.name).suffix.lower()
        kind = 'foto' if extension in ('.jpg','.jpeg','.png') else 'video' if extension in ('.mp4','.webm') else 'document'
        MediaFile.objects.create(thread=message.thread,message=message,file=file,kind=kind,created_by=message.sender)

@login_required
@require_POST
def thread_action(request, thread_id):
    thread=get_object_or_404(user_threads(request.user),pk=thread_id)
    member=thread.ontvangers.get(user=request.user)
    action=request.POST.get('action')
    if action=='archive': member.archived=not member.archived; member.save(update_fields=['archived'])
    elif action=='mute': member.muted=not member.muted; member.save(update_fields=['muted'])
    elif action in ('pause','close') and is_staff(request.user) and not thread.sealed_at:
        require_action(request.user,'communicate_personal' if thread.kind=='bericht' else 'communicate_groups')
        if action=='pause' and not thread.closed: thread.replies_paused=not thread.replies_paused
        if action=='close': thread.closed=True
        thread.save(update_fields=['replies_paused','closed'])
    else:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    return redirect('thread_detail',thread_id=thread.pk)

@login_required
def group_feed(request, group_id):
    from django.db.models import Q
    group=get_object_or_404(groups_for(request.user),pk=group_id)
    from .class_chats import ensure_annual_chat
    parent_chat=ensure_annual_chat(group,request.user) if not is_staff(request.user) else None
    from django.db.models import Subquery
    latest = Message.objects.filter(thread_id=OuterRef('pk')).order_by('-sent_at', '-pk')
    threads=list(user_threads(request.user).filter(groep=group).exclude(kind='ouderchat').annotate(
        last_message=Max('berichten__sent_at'), preview_id=Subquery(latest.values('pk')[:1]),
        unread=Exists(MessageRecipient.objects.filter(thread_id=OuterRef('pk'), user=request.user, read_at=None))
    ).order_by('-last_message'))
    previews = Message.objects.select_related('sender').in_bulk([t.preview_id for t in threads if t.preview_id])
    for thread in threads:
        thread.preview=previews.get(thread.preview_id)
    pupils=[]
    import string, unicodedata
    selected_letter=request.GET.get('letter','').upper()
    if selected_letter not in string.ascii_uppercase and selected_letter!='#': selected_letter=''
    available_letters=set()
    if is_staff(request.user) and can(request.user,'view_pupils'):
        from accounts.access import students_for_staff
        from students.models import StudentGuardian
        from django.db.models import Prefetch
        links=StudentGuardian.objects.filter(guardian__school=request.user.school,guardian__is_active=True,
            guardian__actief=True,guardian__role__in=['ouder','verzorger']).select_related('guardian')
        pupils=students_for_staff(request.user).filter(groep=group).order_by('achternaam','voornaam').prefetch_related(Prefetch('verzorgers',queryset=links,to_attr='contact_links'))
        pupils=list(pupils)
        def initial(pupil):
            name=unicodedata.normalize('NFKD',pupil.achternaam.strip()).encode('ascii','ignore').decode().upper()
            return name[0] if name and name[0] in string.ascii_uppercase else '#'
        available_letters={initial(pupil) for pupil in pupils}
        if selected_letter: pupils=[p for p in pupils if initial(p)==selected_letter]
    return render(request,'communication/group.html',{'groep':group,'threads':threads,'parent_chat':parent_chat,'pupils':pupils,
        'selected_letter':selected_letter,'alphabet':string.ascii_uppercase+'#','available_letters':available_letters})


@login_required
@require_POST
def open_parent_chat(request,group_id):
    from django.core.exceptions import PermissionDenied
    from .class_chats import ensure_annual_chat,eligible_users,sync_members
    from .models import ClassChatMembership
    group=get_object_or_404(groups_for(request.user),pk=group_id)
    if is_staff(request.user):raise PermissionDenied('De klasouderchat is uitsluitend voor ouders/verzorgers.')
    chat=ensure_annual_chat(group,request.user)
    if not chat or not eligible_users(chat).filter(pk=request.user.pk).exists():raise PermissionDenied('Geen toegankelijke ouderchat voor dit schooljaar.')
    with transaction.atomic():
        member=ClassChatMembership.objects.select_for_update().get(chat=chat,user=request.user)
        if member.removed_by_school:raise PermissionDenied('De school heeft je deelname verwijderd. Neem contact op met school.')
        member.active=True;member.save(update_fields=['active'])
        sync_members(chat)
    return redirect('thread_detail',thread_id=chat.thread_id)

@login_required
@require_POST
def leave_parent_chat(request,chat_id):
    from .class_chats import chats_for,sync_members
    chat=get_object_or_404(chats_for(request.user),pk=chat_id)
    chat.memberships.filter(user=request.user).update(active=False)
    sync_members(chat)
    return redirect('group_feed',group_id=chat.group_id)
