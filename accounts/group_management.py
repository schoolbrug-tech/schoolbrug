"""School-scoped group editing and reviewed roster corrections."""
import json
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.utils.crypto import salted_hmac,constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .models import LearningGroup,School,SchoolYear,AppUser,UserRoleAssignment
from .onboarding import require_admin
from .portal_features import record_change
from students.models import Student


def has_relations(group,ignore=()):
    for relation in group._meta.related_objects:
        if relation.related_model._meta.label_lower in ignore:continue
        if relation.related_model.objects.filter(**{relation.field.name:group}).exists():return True
    return False


def validate_year_change(group,year):
    if group.schoolyear_id==(year.pk if year else None):return
    if group.schoolyear_id is None and year:
        if not has_relations(group,('students.student','accounts.userroleassignment')) and not group.leerlingen.exclude(schoolyear=None).exclude(schoolyear=year).exists():return
    if has_relations(group):
        raise ValidationError('Deze groep bevat koppelingen, leerlingen of historie. Maak voor een ander schooljaar een nieuwe groep; bestaande historie wordt niet omgeschreven.')


def state(group):
    data={'id':group.pk,'name':group.naam,'position':group.position,'year':group.schoolyear_id,'chat':group.parent_chat_mode,
          'staff':list(group.userroleassignment_set.order_by('user_id','role').values_list('user_id','role'))}
    return salted_hmac('group-edit',json.dumps(data,sort_keys=True)).hexdigest()


def open_group(user,group_id,lock=False):
    query=LearningGroup.objects.filter(school=user.school,schoolyear__sealed_at__isnull=True)
    if lock:query=query.select_for_update(of=('self',))
    return get_object_or_404(query,pk=group_id)


class EditForm(forms.Form):
    name=forms.CharField(label='Groepsnaam',max_length=100)
    position=forms.IntegerField(label='Rang (lager komt eerder)',min_value=0,max_value=9999,initial=100,help_text='Bij gelijke rang volgen groepen hun nummer en letter: 1, 1A, 1B, 2, 2A, 10. Laat alle rangen op 100 voor deze automatische volgorde.')
    schoolyear=forms.ModelChoiceField(label='Schooljaar',queryset=SchoolYear.objects.none(),required=False)
    parent_chat_mode=forms.ChoiceField(label='Klasouderchat',choices=LearningGroup._meta.get_field('parent_chat_mode').choices)
    teachers=forms.ModelMultipleChoiceField(label='Gekoppelde leraren / mentoren',queryset=AppUser.objects.none(),required=False,widget=forms.CheckboxSelectMultiple)
    signature=forms.CharField(widget=forms.HiddenInput)
    checked=forms.BooleanField(label='Ik heb de naam, leraren en ouderchatinstelling gecontroleerd. Een gewijzigde leraarkoppeling verandert de toegang tot leerlingen in deze groep.')

    def __init__(self,*args,group,**kwargs):
        self.group=group
        super().__init__(*args,**kwargs)
        self.fields['schoolyear'].queryset=SchoolYear.objects.filter(school=group.school,sealed_at=None).order_by('-start_date')
        self.fields['teachers'].queryset=AppUser.objects.filter(school=group.school,role__in=['mentor','leerkracht']).filter(Q(is_active=True,actief=True)|Q(rollen__group=group)).distinct().order_by('achternaam','voornaam','pk')
        self.initial.update(name=group.naam,position=group.position,schoolyear=group.schoolyear_id,parent_chat_mode=group.parent_chat_mode,
            teachers=list(group.userroleassignment_set.filter(role__in=['mentor','leerkracht']).values_list('user_id',flat=True)),signature=state(group))

    def clean(self):
        data=super().clean()
        if 'schoolyear' in data:
            year=data['schoolyear']
            try:validate_year_change(self.group,year)
            except ValidationError as exc:self.add_error('schoolyear',exc)
            if data.get('name') and LearningGroup.objects.filter(school=self.group.school,naam__iexact=data['name'],schoolyear=year).exclude(pk=self.group.pk).exists():
                self.add_error('name','Er bestaat al een groep met deze naam in dit schooljaar.')
        return data


@login_required
@never_cache
def edit(request,group_id):
    require_admin(request.user)
    status=200
    with transaction.atomic():
        if request.method=='POST':School.objects.select_for_update().get(pk=request.user.school_id)
        group=open_group(request.user,group_id,request.method=='POST')
        form=EditForm(request.POST if request.method=='POST' else None,group=group)
        if request.method=='POST' and form.is_valid():
            if not constant_time_compare(form.cleaned_data['signature'],state(group)):
                form.add_error(None,'Deze groep is intussen gewijzigd. Open de pagina opnieuw en controleer de actuele gegevens.');status=409
            else:
                data=form.cleaned_data;old={'naam':group.naam,'rang':group.position,'schooljaar':str(group.schoolyear or ''),'ouderchat':group.parent_chat_mode}
                initial_year=group.schoolyear_id is None
                group.naam=data['name'];group.position=data['position'];group.schoolyear=data['schoolyear'];group.parent_chat_mode=data['parent_chat_mode'];group.save()
                if initial_year and group.schoolyear_id:group.leerlingen.filter(schoolyear=None).update(schoolyear=group.schoolyear)
                selected=list(data['teachers']);ids=[person.pk for person in selected]
                group.userroleassignment_set.filter(role__in=['mentor','leerkracht']).exclude(user_id__in=ids).delete()
                for teacher in selected:UserRoleAssignment.objects.get_or_create(user=teacher,role=teacher.role,group=group)
                if old['naam']!=group.naam:
                    from communication.models import ClassParentChat,MessageThread
                    for chat in ClassParentChat.objects.filter(group=group,archived=False,thread__sealed_at=None,schoolyear__sealed_at=None).select_related('schoolyear'):
                        label=chat.schoolyear.label if chat.schoolyear else 'zonder schooljaar'
                        MessageThread.objects.filter(pk=chat.thread_id).update(title=f'Ouderchat {group.naam} — {label}')
                record_change(request,'Groepsgegevens gewijzigd',old,{'naam':group.naam,'rang':group.position,'schooljaar':str(group.schoolyear or ''),'ouderchat':group.parent_chat_mode})
                messages.success(request,'Groep bijgewerkt. Leerlingen, ouderkoppelingen en dossiers zijn behouden.')
                return redirect('setup_group_edit',group_id=group.pk)
    return render(request,'accounts/group_edit.html',{'form':form,'group':group,'empty':not has_relations(group)},status=status)


@login_required
@never_cache
def order(request):
    require_admin(request.user)
    status=200
    with transaction.atomic():
        if request.method=='POST':School.objects.select_for_update().get(pk=request.user.school_id)
        groups=list(LearningGroup.objects.filter(school=request.user.school,schoolyear__sealed_at__isnull=True))
        signature=salted_hmac('group-order',json.dumps([(g.pk,g.position,g.naam,g.schoolyear_id) for g in groups])).hexdigest()
        class OrderForm(forms.Form):
            signature=forms.CharField(widget=forms.HiddenInput)
        form=OrderForm(request.POST if request.method=='POST' else None,initial={'signature':signature})
        for group in groups:form.fields['group_'+str(group.pk)]=forms.IntegerField(label=group.naam+' — rang',min_value=0,max_value=9999,initial=group.position)
        if request.method=='POST' and form.is_valid():
            if not constant_time_compare(signature,form.cleaned_data['signature']):
                form.add_error(None,'De groepen zijn intussen gewijzigd. Open de actuele lijst.');status=409
            else:
                for group in groups:
                    group.position=form.cleaned_data['group_'+str(group.pk)];group.save(update_fields=['position'])
                messages.success(request,'Groepsvolgorde opgeslagen. Bij gelijke rang wordt op groepsnummer en letter gesorteerd.')
                return redirect('setup_groups')
    return render(request,'shared/form.html',{'title':'Groepen rangschikken — lager eerst; gelijke rang op groepsnummer','form':form},status=status)


@login_required
@never_cache
def roster(request,group_id):
    require_admin(request.user)
    group=open_group(request.user,group_id)
    pupil_queryset=Student.objects.filter(school=request.user.school,groep=group).order_by('achternaam','voornaam','pk')
    class PupilChoices(forms.ModelMultipleChoiceField):
        def label_from_instance(self,obj):return f'{obj.voornaam} {obj.achternaam}'+(' (inactief)' if not obj.actief else '')
    class MoveForm(forms.Form):
        pupils=PupilChoices(label='Leerlingen die verkeerd ingedeeld zijn',queryset=pupil_queryset,widget=forms.CheckboxSelectMultiple)
        target=forms.ModelChoiceField(label='Juiste groep (hetzelfde schooljaar)',queryset=LearningGroup.objects.filter(school=request.user.school,schoolyear_id=group.schoolyear_id,schoolyear__sealed_at__isnull=True).exclude(pk=group.pk))
        def clean_pupils(self):
            value=self.cleaned_data['pupils']
            if value.count()>100:raise ValidationError('Verplaats maximaal 100 leerlingen per controlevoorbeeld.')
            return value
    form=MoveForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        target=form.cleaned_data['target'];selected=list(form.cleaned_data['pupils'])
        payload={'actor':request.user.pk,'school':request.user.school_id,'source':group.pk,'target':target.pk,
            'source_state':state(group),'target_state':state(target),'pupils':[[p.pk,p.updated_at.isoformat()] for p in selected]}
        return render(request,'accounts/group_move_confirm.html',{'group':group,'target':target,'pupils':selected,'token':signing.dumps(payload,salt='group-move',compress=True)})
    return render(request,'accounts/group_roster.html',{'group':group,'pupils':pupil_queryset,'form':form})


@login_required
@require_POST
@never_cache
def move(request,group_id):
    require_admin(request.user)
    try:data=signing.loads(request.POST.get('token',''),salt='group-move',max_age=900)
    except signing.BadSignature:return HttpResponse('Controlevoorbeeld ongeldig of verlopen. Maak een nieuw voorbeeld.',status=400)
    if data['actor']!=request.user.pk or data['school']!=request.user.school_id or data['source']!=group_id or request.POST.get('checked')!='on':return HttpResponse('Controleer en bevestig het verplaatsen opnieuw.',status=400)
    with transaction.atomic():
        School.objects.select_for_update().get(pk=request.user.school_id)
        # Lock groups in deterministic order; the school lock also serializes year sealing.
        locked={pk:open_group(request.user,pk,True) for pk in sorted([data['source'],data['target']])}
        group,target=locked[data['source']],locked[data['target']]
        if group.schoolyear_id!=target.schoolyear_id or not constant_time_compare(state(group),data['source_state']) or not constant_time_compare(state(target),data['target_state']):return HttpResponse('De groepsgegevens zijn gewijzigd. Maak een nieuw controlevoorbeeld.',status=409)
        selected=list(Student.objects.select_for_update().filter(school=request.user.school,groep=group,pk__in=[row[0] for row in data['pupils']]).order_by('pk'))
        current={p.pk:p.updated_at.isoformat() for p in selected}
        if len(current)!=len(data['pupils']) or any(current.get(pk)!=stamp for pk,stamp in data['pupils']):return HttpResponse('De leerlingindeling is gewijzigd. Maak een nieuw controlevoorbeeld.',status=409)
        for pupil in selected:
            pupil.groep=target
            if target.schoolyear_id:pupil.schoolyear=target.schoolyear
            pupil.save(update_fields=['groep','schoolyear','updated_at'])
            record_change(request,'Klasindeling gecorrigeerd',{'groep':group.naam},{'groep':target.naam},student=pupil)
        from communication.models import ClassParentChat
        from communication.class_chats import sync_members
        for chat in ClassParentChat.objects.filter(group__in=[group,target],archived=False):sync_members(chat)
        messages.success(request,f'{len(selected)} leerling(en) verplaatst naar {target.naam}. Ouderkoppelingen en dossiers zijn behouden; controleer eventuele bestaande afspraken apart.')
    return redirect('setup_group_roster',group_id=target.pk)


@login_required
@require_POST
@never_cache
def delete(request,group_id):
    require_admin(request.user)
    with transaction.atomic():
        School.objects.select_for_update().get(pk=request.user.school_id)
        group=open_group(request.user,group_id,True)
        if request.POST.get('checked')!='on' or has_relations(group):
            messages.error(request,'Verwijderen kan alleen na bevestiging als de groep geen leerlingen, medewerkers, berichten of andere koppelingen heeft.')
            return redirect('setup_group_edit',group_id=group.pk)
        group.delete()
    messages.success(request,'Lege groep verwijderd.');return redirect('setup_groups')
