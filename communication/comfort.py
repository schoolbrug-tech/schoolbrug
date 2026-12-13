"""Small communication conveniences; every query retains recipient authorization."""
import io
import json
import re
import zipfile
from datetime import timedelta
from pathlib import PurePosixPath
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .access import user_threads
from .models import Message, MessageThread, MessageRecipient, MessageReaction


@login_required
@require_POST
@never_cache
def read_all(request):
    # Read is not receipt confirmation, questionnaire submission or archive opening.
    count=MessageRecipient.objects.filter(user=request.user,read_at=None,thread__in=user_threads(request.user)).update(read_at=timezone.now())
    messages.success(request,f'{count} gesprekken als gelezen gemarkeerd. Ontvangstbevestigingen en formulieren blijven open.')
    return redirect('inbox')


@login_required
@require_POST
@never_cache
def thanks(request,message_id):
    message=get_object_or_404(Message.objects.filter(thread__in=user_threads(request.user),thread__kind__in=['mededeling','nieuwsbrief'],thread__sealed_at=None),pk=message_id)
    with transaction.atomic():
        thread=get_object_or_404(MessageThread.objects.select_for_update(),pk=message.thread_id,sealed_at=None)
        get_object_or_404(user_threads(request.user),pk=thread.pk)
        reaction,created=MessageReaction.objects.get_or_create(message=message,user=request.user)
        if not created:reaction.delete()
    return redirect('thread_detail',thread_id=message.thread_id)


@login_required
@never_cache
def bundle(request,group_id):
    from .portal_features import library_selection
    group,media=library_selection(request.user,group_id,request.GET)
    files=list(media.order_by('pk')[:101])
    max_bytes=100*1024*1024
    too_large=len(files)>100 or sum(f.byte_size for f in files)>max_bytes
    if request.method!='POST':
        return render(request,'communication/bundle.html',{'group':group,'files':files,'too_large':too_large})
    if request.POST.get('checked')!='on' or too_large or not files:
        return HttpResponse('Controleer de selectie: maximaal 100 bestanden en 100 MB.',status=400)
    output=io.BytesIO();total=0
    try:
        with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED) as archive:
            for item in files:
                # Same authorization as individual downloads, checked again before reading.
                if not user_threads(request.user).filter(pk=item.thread_id).exists():
                    return HttpResponse('Toegang gewijzigd; selecteer de bestanden opnieuw.',status=403)
                with item.file.open('rb') as source:
                    data=source.read(max_bytes-total+1)
                total+=len(data)
                if total>max_bytes:return HttpResponse('De selectie is groter dan 100 MB.',status=400)
                name=PurePosixPath(item.original_name.replace('\\','/')).name
                name=re.sub(r'[^\w.() -]','_',name)[:160].strip('. ') or 'bijlage'
                archive.writestr(f'{item.pk}-{name}',data)
        if not all(user_threads(request.user).filter(pk=f.thread_id).exists() for f in files):
            return HttpResponse('Toegang gewijzigd; download afgebroken.',status=403)
    except (OSError,ValueError):
        return HttpResponse('Een bestand is niet beschikbaar. Er wordt geen gedeeltelijke bundel verstuurd.',status=409)
    output.seek(0)
    return FileResponse(output,as_attachment=True,filename=f'schoolbrug-groep-{group.pk}.zip',content_type='application/zip')


def personal_reminders(limit=100):
    """One generic opt-in summary, with an atomic due-time claim across workers."""
    from accounts.models import AppUser
    from django.conf import settings
    from .notification_preferences import enabled
    from .push import quiet_now,valid_endpoint,webpush,WebPushException
    if not settings.WEBPUSH_PRIVATE_KEY or not settings.WEBPUSH_SUBJECT:return 0
    now=timezone.now();count=0
    users=AppUser.objects.filter(personal_reminder_minutes__in=[60,1440],next_personal_reminder_at__lte=now,is_active=True,actief=True,school__actief=True).order_by('next_personal_reminder_at')[:limit]
    for user in users:
        if quiet_now(user,now):continue
        if not AppUser.objects.filter(pk=user.pk,personal_reminder_minutes=user.personal_reminder_minutes,next_personal_reminder_at__lte=now).update(next_personal_reminder_at=now+timedelta(minutes=user.personal_reminder_minutes)):continue
        unread=user_threads(user).filter(ontvangers__user=user,ontvangers__read_at=None,ontvangers__muted=False,ontvangers__archived=False,sealed_at=None)
        if not any(enabled(user,t) for t in unread):continue
        for sub in user.push_subscriptions.all():
            if not valid_endpoint(sub.endpoint):sub.delete();continue
            try:
                webpush(subscription_info={'endpoint':sub.endpoint,'keys':sub.keys},data=json.dumps({'title':'SchoolBrug','body':'Er staan nog ongelezen berichten voor je klaar.','url':'/berichten/'}),vapid_private_key=settings.WEBPUSH_PRIVATE_KEY,vapid_claims={'sub':settings.WEBPUSH_SUBJECT},timeout=15,ttl=3600)
            except WebPushException as exc:
                if exc.response is not None and exc.response.status_code in (404,410):sub.delete()
            except (OSError,ValueError):pass
        count+=1
    return count
