"""Health information and review, scoped to current child and school links."""
import uuid
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_http_methods
from accounts.access import children_for, students_for_staff, is_staff
from accounts.permissions import can, require_action
from .models import Student
from .medical_models import MedicalRecord, MedicalRevision, MedicalAccessLog

CATEGORIES=[('allergy','Allergie'),('condition','Relevant medisch aandachtspunt'),('medicine','Medicatieafspraak'),('other','Overige noodzakelijke gezondheidsinformatie')]
FIELDS=[('category','Soort'),('title','Onderwerp'),('details','Aandachtspunten voor school'),('instructions','Aangeleverde instructie / afgesproken handelwijze'),('location','Bewaarplaats / aanwezig op school'),('times','Afgesproken innametijden'),('parent_request','Verzoek aan school'),('start','Begindatum'),('end','Einddatum'),('check_date','Opnieuw controleren op'),('active','Actueel')]


def parent(user):
    return user.role in ('ouder','verzorger') and not user.is_superuser


def readable_students(user):
    if not user.is_active or not user.actief:raise PermissionDenied
    if parent(user):
        if not user.school.portal_options.get('medical',True):raise PermissionDenied
        return children_for(user).filter(groep__school=user.school)
    if not is_staff(user):
        raise PermissionDenied
    require_action(user,'view_pupils')
    require_action(user,'view_medical')
    return students_for_staff(user).filter(groep__school=user.school)


def may_submit(user):
    return parent(user) or can(user,'submit_medical')


def log(user,student,action,record=None,revision=None):
    MedicalAccessLog.objects.create(student=student,actor=user,action=action,
        record_id=record.pk if record else None,revision_id=revision.pk if revision else None)


def present(data):
    category=dict(CATEGORIES)
    requests={'unknown':'Nog niet afgesproken','yes':'Ouder verzoekt school toe te dienen','no':'Geen verzoek aan school om toe te dienen'}
    return [{'label':label,'value':category.get(data.get(key),'Niet ingevuld') if key=='category' else
        requests.get(data.get(key),'Niet ingevuld') if key=='parent_request' else
        ('Ja' if data.get(key,True) else 'Nee') if key=='active' else data.get(key) or 'Niet ingevuld'} for key,label in FIELDS]


class MedicalForm(forms.Form):
    category=forms.ChoiceField(label='Soort',choices=CATEGORIES)
    title=forms.CharField(label='Onderwerp',max_length=150)
    details=forms.CharField(label='Aandachtspunten voor school',max_length=3000,widget=forms.Textarea(attrs={'rows':3}))
    instructions=forms.CharField(label='Aangeleverde instructie / afgesproken handelwijze',max_length=3000,required=False,widget=forms.Textarea(attrs={'rows':3}),help_text='Neem alleen bestaande instructies over. SchoolBrug geeft geen behandeladvies en berekent geen doseringen.')
    location=forms.CharField(label='Bewaarplaats / aanwezig op school',max_length=200,required=False)
    times=forms.CharField(label='Afgesproken innametijden',max_length=300,required=False,help_text='Alleen vastlegging. Er worden geen medicatiealarmen of toedieningsregistraties gemaakt.')
    parent_request=forms.ChoiceField(label='Verzoek aan school',choices=[('unknown','Nog niet afgesproken'),('yes','Ouder verzoekt school toe te dienen'),('no','Geen verzoek aan school om toe te dienen')],initial='unknown',help_text='Een verzoek is geen bevestiging dat school de handeling kan of zal uitvoeren.')
    start=forms.DateField(label='Begindatum',required=False,widget=forms.DateInput(attrs={'type':'date'}))
    end=forms.DateField(label='Einddatum',required=False,widget=forms.DateInput(attrs={'type':'date'}))
    check_date=forms.DateField(label='Opnieuw controleren op',required=False,widget=forms.DateInput(attrs={'type':'date'}))
    active=forms.BooleanField(label='Actueel (uitzetten stelt intrekken voor)',required=False,initial=True)
    base_version=forms.IntegerField(min_value=0,widget=forms.HiddenInput,initial=0)
    request_id=forms.UUIDField(widget=forms.HiddenInput)
    checked=forms.BooleanField(label='Dit is noodzakelijk voor school. Ik heb de gegevens en het betreffende kind gecontroleerd.')

    def clean(self):
        data=super().clean()
        if data.get('start') and data.get('end') and data['end']<data['start']:
            self.add_error('end','De einddatum mag niet voor de begindatum liggen.')
        if data.get('category')=='medicine' and not data.get('instructions'):
            self.add_error('instructions','Vermeld de aangeleverde instructie of geef aan dat deze nog met school moet worden afgesproken.')
        return data

    def payload(self):
        return {key:(self.cleaned_data[key].isoformat() if key in ('start','end','check_date') and self.cleaned_data[key] else self.cleaned_data[key]) for key,_ in FIELDS}


class ReviewForm(forms.Form):
    decision=forms.ChoiceField(label='Afhandeling',choices=[('accepted','Overnemen'),('rejected','Afwijzen')])
    school_arrangement=forms.ChoiceField(label='Uitvoering door school',choices=[('information','Alleen informatie ontvangen'),('agreed','Uitvoeringsafspraak bevestigd'),('not_agreed','Geen uitvoeringsafspraak')])
    review_note=forms.CharField(label='Toelichting voor gekoppelde verzorgers en bevoegde medewerkers',max_length=2000,widget=forms.Textarea(attrs={'rows':3}))
    checked=forms.BooleanField(label='Ik heb dit doorgenomen en eventuele uitvoeringsafspraken volgens het schoolprotocol gecontroleerd. Dit is geen medische beoordeling.')


@login_required
@never_cache
@require_safe
def overview(request,student_id):
    student=get_object_or_404(readable_students(request.user),pk=student_id)
    records=student.medical_records.all()
    active=[]
    for record in records.filter(version__gt=0):
        today=timezone.localdate().isoformat()
        active.append({'record':record,'fields':present(record.data),
            'expired':bool(record.data.get('end') and record.data['end']<today),
            'check_due':bool(record.data.get('check_date') and record.data['check_date']<=today),
            'review':record.revisions.filter(status='accepted').select_related('reviewer').order_by('-reviewed_at','-pk').first()})
    pending=MedicalRevision.objects.filter(record__student=student,status='pending').select_related('author','record')
    log(request.user,student,'view')
    return render(request,'students/medical.html',{'student':student,'entries':active,'pending':pending,
        'may_submit':may_submit(request.user),'may_review':not parent(request.user) and can(request.user,'review_medical'),
        'has_legacy':bool(student.medische_info)})


@login_required
@never_cache
@require_http_methods(['GET','POST'])
def propose(request,student_id,record_id=None):
    student=get_object_or_404(readable_students(request.user),pk=student_id)
    if not may_submit(request.user): raise PermissionDenied
    record=get_object_or_404(MedicalRecord,pk=record_id,student=student) if record_id else None
    initial=dict(record.data) if record else {}
    initial.update(base_version=record.version if record else 0,request_id=uuid.uuid4())
    form=MedicalForm(request.POST if request.method=='POST' else None,initial=initial)
    status=200
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            Student.objects.select_for_update().get(pk=student.pk)
            # Recheck access after the lock, not only before rendering the form.
            get_object_or_404(readable_students(request.user),pk=student.pk)
            old=MedicalRevision.objects.filter(request_id=form.cleaned_data['request_id']).first()
            if old:
                if old.author_id!=request.user.pk or old.record.student_id!=student.pk or (record and old.record_id!=record.pk): raise PermissionDenied
                return redirect('medical_revision',student_id=student.pk,revision_id=old.pk)
            if record: record=MedicalRecord.objects.select_for_update().get(pk=record.pk)
            if form.cleaned_data['base_version']!=(record.version if record else 0):
                form.add_error(None,'Deze gegevens zijn inmiddels gewijzigd. Open de actuele gegevens en dien je wijziging opnieuw in.')
                status=409
            else:
                if not record: record=MedicalRecord.objects.create(student=student)
                revision=MedicalRevision.objects.create(record=record,author=request.user,
                    request_id=form.cleaned_data['request_id'],base_version=record.version,before=record.data,proposed=form.payload())
                log(request.user,student,'propose',record,revision)
                messages.success(request,'Doorgegeven aan school. Dit voorstel is zichtbaar als nog niet doorgenomen; bestaande afspraken zijn niet gewijzigd.')
                return redirect('medical_revision',student_id=student.pk,revision_id=revision.pk)
    log(request.user,student,'open_proposal',record)
    return render(request,'students/medical_form.html',{'student':student,'form':form},status=status)


@login_required
@never_cache
@require_http_methods(['GET','POST'])
def revision_detail(request,student_id,revision_id):
    student=get_object_or_404(readable_students(request.user),pk=student_id)
    revision=get_object_or_404(MedicalRevision.objects.select_related('author','reviewer','record'),pk=revision_id,record__student=student)
    may_review=not parent(request.user) and can(request.user,'review_medical')
    form=ReviewForm(request.POST if request.method=='POST' else None)
    status=200
    if request.method=='POST':
        if not may_review: raise PermissionDenied
        if form.is_valid():
            if form.cleaned_data['decision']=='accepted' and form.cleaned_data['school_arrangement']=='agreed' and revision.proposed.get('category')=='medicine' and revision.proposed.get('parent_request')!='yes':
                form.add_error('school_arrangement','Bevestig hier geen uitvoering zonder een vastgelegd ouderverzoek. Stem dit eerst met de betrokkenen af.')
        if form.is_valid():
            with transaction.atomic():
                Student.objects.select_for_update().get(pk=student.pk)
                get_object_or_404(readable_students(request.user),pk=student.pk)
                revision=MedicalRevision.objects.select_for_update().get(pk=revision.pk)
                record=MedicalRecord.objects.select_for_update().get(pk=revision.record_id)
                if revision.status!='pending':
                    messages.info(request,'Deze wijziging is al afgehandeld.')
                    return redirect('medical_revision',student_id=student.pk,revision_id=revision.pk)
                if form.cleaned_data['decision']=='accepted' and record.version!=revision.base_version:
                    form.add_error(None,'Een andere wijziging is al overgenomen. Dit voorstel kan niet over de nieuwe gegevens worden geschreven. Wijs het af met een toelichting en maak zo nodig een nieuw voorstel.')
                    status=409
                else:
                    if form.cleaned_data['decision']=='accepted':
                        record.data=revision.proposed
                        record.version+=1
                        record.active=record.data.get('active',True)
                        record.save()
                    revision.status=form.cleaned_data['decision']
                    revision.school_arrangement=form.cleaned_data['school_arrangement']
                    revision.review_note=form.cleaned_data['review_note']
                    revision.reviewer=request.user
                    revision.reviewed_at=timezone.now()
                    revision.save()
                    log(request.user,student,revision.status,record,revision)
                    return redirect('medical_revision',student_id=student.pk,revision_id=revision.pk)
    log(request.user,student,'view_revision',revision.record,revision)
    return render(request,'students/medical_revision.html',{'student':student,'revision':revision,
        'before':present(revision.before),'proposed':present(revision.proposed),
        'current':present(revision.record.data),'form':form,'may_review':may_review},status=status)


@login_required
@never_cache
@require_safe
def history(request,student_id):
    student=get_object_or_404(readable_students(request.user),pk=student_id)
    revisions=MedicalRevision.objects.filter(record__student=student).select_related('author','reviewer')
    log(request.user,student,'history')
    return render(request,'students/medical_history.html',{'student':student,'page':Paginator(revisions,25).get_page(request.GET.get('page'))})


@login_required
@never_cache
@require_safe
def access_history(request,student_id):
    from accounts.onboarding import require_admin
    require_admin(request.user)
    student=get_object_or_404(readable_students(request.user),pk=student_id)
    log(request.user,student,'access_history')
    return render(request,'students/medical_access.html',{'student':student,
        'page':Paginator(student.medical_access_log.select_related('actor'),50).get_page(request.GET.get('page'))})


@login_required
@never_cache
@require_safe
def legacy(request,student_id):
    from accounts.onboarding import require_admin
    require_admin(request.user)
    student=get_object_or_404(readable_students(request.user),pk=student_id)
    log(request.user,student,'legacy_view')
    return render(request,'students/medical_legacy.html',{'student':student})


@login_required
@never_cache
@require_safe
def queue(request):
    if parent(request.user): raise PermissionDenied
    students=readable_students(request.user)
    revisions=MedicalRevision.objects.filter(record__student__in=students,status='pending').select_related('record__student').order_by('created_at','pk')
    page=Paginator(revisions,25).get_page(request.GET.get('page'))
    for student in {r.record.student_id:r.record.student for r in page}.values():
        log(request.user,student,'queue')
    return render(request,'students/medical_queue.html',{'page':page})
