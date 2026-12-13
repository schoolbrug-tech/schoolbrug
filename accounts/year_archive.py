"""Explicit school-year snapshots. No historical access inferred from dates alone."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q,F
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .models import SchoolYear,YearEnrollment,ArchiveGrant,School
from .access import is_staff,groups_for
from .onboarding import require_admin


def archive_threads(user):
    from communication.models import MessageThread
    grants=ArchiveGrant.objects.filter(user=user,revoked_at=None,thread__school=user.school,thread__sealed_at__isnull=False)
    if is_staff(user):
        grants=grants.filter(staff=True).exclude(thread__kind='ouderchat')
    else:
        grants=grants.filter(staff=False,enrollment__guardian=user,enrollment__revoked_at=None,
            enrollment__student__school=user.school,enrollment__student__verzorgers__guardian=user,
            enrollment__schoolyear__school=user.school,enrollment__schoolyear_id=F('thread__schoolyear_id'))
    return MessageThread.objects.filter(school=user.school,school__actief=True,ontvangers__user=user,
        pk__in=grants.values('thread_id')).distinct()


@transaction.atomic
def seal(user,year,thread_ids):
    require_admin(user)
    School.objects.select_for_update().get(pk=user.school_id)
    year=get_object_or_404(SchoolYear.objects.select_for_update(),pk=year.pk,school=user.school)
    if year.sealed_at:raise forms.ValidationError('Dit schooljaar is al afgesloten.')
    if year.end_date>=timezone.localdate():raise forms.ValidationError('Sluit alleen een afgelopen schooljaar af.')
    from students.models import StudentGuardian
    from communication.models import MessageThread,PendingPush
    threads=list(MessageThread.objects.select_for_update().filter(school=user.school,pk__in=thread_ids,sealed_at=None).filter(Q(schoolyear=year)|Q(schoolyear=None)))
    if len(threads)!=len(set(thread_ids)):raise forms.ValidationError('Selecteer uitsluitend toegankelijke, nog niet afgesloten gesprekken van dit jaar of zonder jaar.')
    # The administrator confirms this roster before creating snapshots. No later entrants are added.
    links=StudentGuardian.objects.filter(student__school=user.school,student__groep__schoolyear=year,
        guardian__school=user.school,guardian__is_active=True,guardian__actief=True,
        guardian__role__in=['ouder','verzorger']).select_related('student__groep','guardian')
    snapshots=list(YearEnrollment.objects.filter(schoolyear=year,revoked_at=None,student__school=user.school,
        guardian__school=user.school,guardian__is_active=True,guardian__actief=True,guardian__role__in=['ouder','verzorger'],
        student__verzorgers__guardian_id=F('guardian_id'),group__school=user.school).distinct())
    for link in links:
        enrollment,_=YearEnrollment.objects.get_or_create(schoolyear=year,student=link.student,
            guardian=link.guardian,group=link.student.groep,defaults={'group_name':link.student.groep.naam})
        if not enrollment.revoked_at and enrollment.pk not in {e.pk for e in snapshots}:snapshots.append(enrollment)
    now=timezone.now()
    for thread in threads:
        for member in thread.ontvangers.select_related('user'):
            person=member.user
            if person.school_id!=user.school_id or not person.is_active or not person.actief:continue
            if is_staff(person):
                if thread.kind=='ouderchat':continue
                if thread.groep_id and not groups_for(person).filter(pk=thread.groep_id).exists():continue
                if thread.student_id:
                    from accounts.access import students_for_staff
                    if not students_for_staff(person).filter(pk=thread.student_id).exists():continue
                ArchiveGrant.objects.create(thread=thread,user=person,staff=True)
            else:
                if thread.kind=='ouderchat':
                    chat=getattr(thread,'class_parent_chat',None)
                    if not chat or not chat.memberships.filter(user=person,active=True,removed_by_school=False).exists():continue
                eligible=[e for e in snapshots if e.guardian_id==person.pk and (not thread.student_id or e.student_id==thread.student_id) and (not thread.groep_id or e.group_id==thread.groep_id)]
                for enrollment in eligible:ArchiveGrant.objects.create(thread=thread,user=person,enrollment=enrollment)
        thread.schoolyear=year;thread.sealed_at=now;thread.closed=True
        thread.save(update_fields=['schoolyear','sealed_at','closed'])
        PendingPush.objects.filter(message__thread=thread,sent_at=None).update(sent_at=now)
    year.sealed_at=now;year.save(update_fields=['sealed_at'])
    return len(threads)


@login_required
@never_cache
def manage(request,year_id):
    require_admin(request.user)
    year=get_object_or_404(SchoolYear,pk=year_id,school=request.user.school)
    from communication.models import MessageThread
    from students.models import StudentGuardian
    class ThreadChoices(forms.ModelMultipleChoiceField):
        def label_from_instance(self,obj):return f'{obj.title} · {obj.groep.naam if obj.groep_id else "schoolbreed / persoonlijk"} · {obj.created_at:%d-%m-%Y}'
    class SealForm(forms.Form):
        threads=ThreadChoices(label='Gesprekken die bij dit jaar horen',queryset=MessageThread.objects.filter(school=request.user.school,sealed_at=None).filter(Q(schoolyear=year)|Q(schoolyear=None)).select_related('groep'),required=False,widget=forms.CheckboxSelectMultiple)
        checked=forms.BooleanField(label='Ik heb de getoonde historische leerling-/ouderkoppelingen en geselecteerde gesprekken gecontroleerd. Dit archief wordt alleen-lezen; niet-gekoppelde deelnemers krijgen geen oudertoegang.')
    form=SealForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        try:count=seal(request.user,year,list(form.cleaned_data['threads'].values_list('pk',flat=True)))
        except forms.ValidationError as exc:form.add_error(None,exc)
        else:
            messages.success(request,f'Schooljaar afgesloten; {count} gesprekken vastgelegd.')
            return redirect('year_archive_manage',year_id=year.pk)
    roster=StudentGuardian.objects.filter(student__school=request.user.school,student__groep__schoolyear=year,guardian__school=request.user.school).select_related('student__groep','guardian')
    return render(request,'accounts/year_archive.html',{'year':year,'form':form,'roster':roster,
        'enrollments':YearEnrollment.objects.filter(schoolyear=year).select_related('student','guardian'),
        'grants':ArchiveGrant.objects.filter(thread__schoolyear=year,thread__school=request.user.school,revoked_at=None).select_related('user','thread','enrollment')})


@login_required
@never_cache
def enrollment(request,year_id):
    require_admin(request.user)
    year=get_object_or_404(SchoolYear,pk=year_id,school=request.user.school,sealed_at=None)
    from students.models import Student
    from .models import AppUser,LearningGroup
    class EnrollmentForm(forms.Form):
        student=forms.ModelChoiceField(label='Leerling',queryset=Student.objects.filter(school=request.user.school))
        guardian=forms.ModelChoiceField(label='Gekoppelde verzorger',queryset=AppUser.objects.filter(school=request.user.school,role__in=['ouder','verzorger'],is_active=True,actief=True))
        group=forms.ModelChoiceField(label='Historische groep (bestaande groepsidentiteit)',queryset=LearningGroup.objects.filter(school=request.user.school))
        group_name=forms.CharField(label='Groepsnaam in dit schooljaar',max_length=100)
        checked=forms.BooleanField(label='Ik heb gecontroleerd dat deze leerling en verzorger bij deze historische groep horen. Dit geeft nog geen toegang: bij afsluiten worden uitsluitend bestaande gespreksdeelnemers vastgelegd.')
        def clean(self):
            data=super().clean()
            if data.get('student') and data.get('guardian') and not data['student'].verzorgers.filter(guardian=data['guardian']).exists():self.add_error('guardian','Deze verzorger is niet meer aan de leerling gekoppeld.')
            return data
    form=EnrollmentForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            School.objects.select_for_update().get(pk=request.user.school_id)
            get_object_or_404(SchoolYear,pk=year.pk,sealed_at=None)
            data=form.cleaned_data
            YearEnrollment.objects.update_or_create(schoolyear=year,student=data['student'],guardian=data['guardian'],group=data['group'],defaults={'group_name':data['group_name']})
        return redirect('year_archive_manage',year_id=year.pk)
    return render(request,'shared/form.html',{'form':form,'title':'Historische koppeling controleren — '+year.label})


@login_required
@require_POST
def revoke(request,grant_id):
    require_admin(request.user)
    grant=get_object_or_404(ArchiveGrant,pk=grant_id,thread__school=request.user.school)
    grant.revoked_at=timezone.now();grant.save(update_fields=['revoked_at'])
    return redirect('year_archive_manage',year_id=grant.thread.schoolyear_id)
