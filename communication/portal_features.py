"""Authorized shared child threads, searchable library, and versioned corrections."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from accounts.access import students_for_staff,groups_for,is_staff
from accounts.permissions import require_action
from accounts.models import AppUser,UserRoleAssignment
from .access import user_threads
from .models import MessageThread,MessageRecipient,Message,MediaFile


def filter_children(user):
    from students.models import Student
    from accounts.models import ArchiveGrant
    from accounts.year_archive import archive_threads
    from accounts.access import children_for
    current=students_for_staff(user) if is_staff(user) else children_for(user)
    archived=archive_threads(user)
    ids=Q(pk__in=current.values('pk'))|Q(pk__in=archived.exclude(student=None).values('student_id'))
    if not is_staff(user):
        grants=ArchiveGrant.objects.filter(user=user,revoked_at=None,thread__in=archived,enrollment__guardian=user,
            enrollment__revoked_at=None,enrollment__student__verzorgers__guardian=user)
        ids|=Q(pk__in=grants.values('enrollment__student_id'))
    return Student.objects.filter(school=user.school).filter(ids).distinct()


@login_required
@never_cache
def child_conversation(request,student_id):
    require_action(request.user,'communicate_personal');require_action(request.user,'view_pupils')
    student=get_object_or_404(students_for_staff(request.user),pk=student_id)
    guardians=AppUser.objects.filter(school=request.user.school,is_active=True,actief=True,role__in=['ouder','verzorger'],kinderen__student=student)
    teacher_choices=AppUser.objects.filter(school=request.user.school,is_active=True,actief=True,role__in=['mentor','leerkracht'],rollen__group=student.groep).distinct()
    class ChildForm(forms.Form):
        parents=forms.ModelMultipleChoiceField(label='Verzorgers die mogen meelezen',queryset=guardians,widget=forms.CheckboxSelectMultiple)
        teachers=forms.ModelMultipleChoiceField(label='Toegewezen duoleraren',queryset=teacher_choices,required=False,widget=forms.CheckboxSelectMultiple)
        body=forms.CharField(label='Eerste bericht',max_length=20000,widget=forms.Textarea)
        checked=forms.BooleanField(label='Ik heb de deelnemers gecontroleerd. Zij kunnen alle berichten in dit nieuwe kindgesprek lezen.')
    form=ChildForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            thread=MessageThread.objects.create(school=request.user.school,student=student,child_conversation=True,
                schoolyear=student.groep.schoolyear,kind='bericht',created_by=request.user,title='Kindgesprek '+student.voornaam+' '+student.achternaam)
            people=set(form.cleaned_data['parents'])|set(form.cleaned_data['teachers'])|{request.user}
            for person in people:MessageRecipient.objects.create(thread=thread,user=person,read_at=timezone.now() if person==request.user else None)
            message=Message.objects.create(thread=thread,sender=request.user,body=form.cleaned_data['body'])
            from .push import enqueue
            enqueue(message)
        return redirect('thread_detail',thread_id=thread.pk)
    return render(request,'shared/form.html',{'form':form,'title':'Nieuw kindgesprek — '+student.voornaam})


def library_selection(user,group_id,params):
    from accounts.models import LearningGroup
    from accounts.year_archive import archive_threads
    group=get_object_or_404(LearningGroup.objects.filter(school=user.school).filter(Q(pk__in=groups_for(user))|Q(pk__in=archive_threads(user).values('groep_id'))),pk=group_id)
    media=MediaFile.objects.filter(thread__in=user_threads(user)).filter(Q(thread__groep=group)|Q(thread__activity__groepen=group)).exclude(file='').select_related('thread').distinct()
    if params.get('year','').isdigit():media=media.filter(thread__schoolyear_id=int(params['year']))
    kind=params.get('kind','')
    if kind in ('foto','video','document'):media=media.filter(kind=kind)
    for key,lookup in [('from','created_at__date__gte'),('until','created_at__date__lte')]:
        from datetime import date
        try:value=date.fromisoformat(params.get(key,''))
        except ValueError:continue
        media=media.filter(**{lookup:value})
    return group,media


@login_required
@never_cache
def library(request,group_id):
    group,media=library_selection(request.user,group_id,request.GET)
    params=request.GET.copy();params.pop('page',None)
    return render(request,'communication/library.html',{'preserved_filters':params.urlencode(),'group':group,'page':Paginator(media.order_by('-created_at','-pk'),24).get_page(request.GET.get('page'))})


@login_required
@never_cache
def correct_announcement(request,message_id):
    require_action(request.user,'communicate_groups')
    message=get_object_or_404(Message.objects.filter(thread__in=user_threads(request.user),thread__kind__in=['mededeling','nieuwsbrief'],thread__sealed_at=None),pk=message_id)
    if message.sender_id!=request.user.pk and request.user.role!='beheerder' and not request.user.is_superuser:raise PermissionDenied
    class CorrectionForm(forms.Form):
        body=forms.CharField(label='Gecorrigeerde tekst',max_length=20000,widget=forms.Textarea)
        version=forms.IntegerField(widget=forms.HiddenInput,min_value=0)
        checked=forms.BooleanField(label='Ouders zien dat dit bericht gewijzigd is. Een eerdere ontvangstbevestiging geldt niet voor de nieuwe tekst.')
    form=CorrectionForm(request.POST if request.method=='POST' else None,initial={'body':message.body,'version':message.edit_version})
    status=200
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            thread=get_object_or_404(MessageThread.objects.select_for_update(),pk=message.thread_id,sealed_at=None)
            get_object_or_404(user_threads(request.user),pk=thread.pk)
            message=Message.objects.select_for_update().get(pk=message.pk)
            if message.edit_version!=form.cleaned_data['version']:
                form.add_error(None,'Dit bericht is inmiddels gewijzigd. Open de actuele versie.');status=409
            elif message.body==form.cleaned_data['body']:return redirect('thread_detail',thread_id=message.thread_id)
            else:
                from .models import MessageCorrection
                MessageCorrection.objects.create(message=message,actor=request.user,before=message.body,after=form.cleaned_data['body'],receipt_snapshot={str(r.user_id):{'read_at':r.read_at.isoformat() if r.read_at else None,'confirmed_at':r.confirmed_at.isoformat() if r.confirmed_at else None} for r in message.thread.ontvangers.all()})
                message.body=form.cleaned_data['body'];message.edit_version+=1;message.edited_at=timezone.now();message.save(update_fields=['body','edit_version','edited_at'])
                message.thread.ontvangers.exclude(user=request.user).update(read_at=None,archived=False,confirmed_at=None)
                messages.success(request,'Mededeling gecorrigeerd. Ontvangers zien de wijzigingsaanduiding; een eerdere bevestiging blijft in de correctiehistorie vastgelegd.')
                return redirect('thread_detail',thread_id=message.thread_id)
    return render(request,'shared/form.html',{'form':form,'title':'Mededeling corrigeren'},status=status)


@login_required
@never_cache
def correction_history(request,message_id):
    message=get_object_or_404(Message.objects.filter(thread__in=user_threads(request.user)),pk=message_id)
    return render(request,'communication/corrections.html',{'message':message,'corrections':message.corrections.select_related('actor')})
