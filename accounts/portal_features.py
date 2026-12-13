"""Child navigation, emergency contacts and non-medical change handling."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404,redirect,render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .access import children_for,students_for_staff,is_staff
from .permissions import require_action,can
from .models import SchoolUpdate,GroupNotificationPreference
from students.models import EmergencyContact

CONTACT_FIELDS=['voornaam','achternaam','email','telefoon','adres','postcode','plaats']


def pupils(user):
    if is_staff(user):
        require_action(user,'view_pupils')
        return students_for_staff(user)
    return children_for(user)


def snapshot(person,fields=CONTACT_FIELDS):
    return {name:str(getattr(person,name) or '') for name in fields}


def record_change(request,kind,before,after,student=None,subject=None):
    if before==after:return
    SchoolUpdate.objects.create(school=request.user.school,actor=request.user,subject=subject,
        student=student,kind=kind,before=before,after=after)


@login_required
@never_cache
def child_portal(request,student_id):
    choices=pupils(request.user).select_related('groep')
    if request.GET.get('child'):
        if not request.GET['child'].isdigit():
            from django.http import Http404
            raise Http404
        target=get_object_or_404(choices,pk=request.GET.get('child'))
        return redirect('child_portal',student_id=target.pk)
    student=get_object_or_404(choices,pk=student_id)
    tab=request.GET.get('tab','overview')
    if tab not in ('overview','contacts','records'):tab='overview'
    staff=is_staff(request.user)
    return render(request,'accounts/child_portal.html',{'student':student,'tab':tab,'child_choices':choices,
        'contacts':student.emergency_contacts.filter(active=True),
        'can_contacts':not is_staff(request.user) or can(request.user,'manage_contacts'),
        'can_medical':can(request.user,'view_medical') if staff else request.user.school.portal_options.get('medical',True),
        'show_emergency':staff or request.user.school.portal_options.get('emergency',True),
        'show_records':staff or request.user.school.portal_options.get('records',True),
        'can_records':not staff or request.user.is_superuser or (request.user.role in ('leerkracht','mentor','beheerder') and can(request.user,'view_dossiers'))})


@login_required
@never_cache
def emergency_edit(request,student_id,contact_id=None):
    student=get_object_or_404(pupils(request.user),pk=student_id)
    if not is_staff(request.user) and not request.user.school.portal_options.get('emergency',True):raise PermissionDenied
    if is_staff(request.user):require_action(request.user,'manage_contacts')
    contact=get_object_or_404(EmergencyContact,pk=contact_id,student=student) if contact_id else None
    class ContactForm(forms.ModelForm):
        class Meta:
            model=EmergencyContact;fields=['name','relationship','phone','priority','active']
        def clean_phone(self):
            value=self.cleaned_data['phone'].strip()
            if sum(c.isdigit() for c in value)<6:raise forms.ValidationError('Vul een bereikbaar telefoonnummer in.')
            return value
    fields=['name','relationship','phone','priority','active']
    before=snapshot(contact,fields) if contact else {}
    form=ContactForm(request.POST if request.method=='POST' else None,instance=contact)
    if request.method=='POST' and form.is_valid():
        person=form.save(commit=False);person.student=student;person.save()
        record_change(request,'Noodcontact gewijzigd',before,snapshot(person,fields),student=student)
        messages.success(request,'Noodcontact opgeslagen. Dit maakt geen account aan en verleent geen toegang.')
        return redirect('child_portal',student_id=student.pk)
    return render(request,'shared/form.html',{'form':form,'title':'Noodcontact bij '+student.voornaam})


def updates_for(user):
    updates=SchoolUpdate.objects.filter(school=user.school)
    if user.role=='beheerder' or user.is_superuser:return updates
    if not is_staff(user):raise PermissionDenied
    require_action(user,'view_pupils')
    return updates.filter(Q(student__in=students_for_staff(user))|Q(student=None,subject__kinderen__student__in=students_for_staff(user))).distinct()


@login_required
@never_cache
def update_list(request):
    from django.core.paginator import Paginator
    changes=updates_for(request.user).select_related('actor','subject','student','reviewed_by')
    if request.GET.get('status')!='all':changes=changes.filter(reviewed_at=None)
    return render(request,'accounts/updates.html',{'page':Paginator(changes,25).get_page(request.GET.get('page'))})


@login_required
@require_POST
def update_seen(request,update_id):
    change=get_object_or_404(updates_for(request.user),pk=update_id)
    change.reviewed_at=timezone.now();change.reviewed_by=request.user;change.save(update_fields=['reviewed_at','reviewed_by'])
    return redirect('school_updates')


@login_required
@never_cache
def portal_settings(request):
    from .onboarding import require_admin
    require_admin(request.user)
    keys={'medical':'Gezondheid tonen aan ouders','records':'Kinddossier tonen aan ouders','emergency':'Noodcontacten tonen aan ouders'}
    class OptionsForm(forms.Form):pass
    for key,label in keys.items():OptionsForm.base_fields[key]=forms.BooleanField(label=label,required=False)
    form=OptionsForm(request.POST if request.method=='POST' else None,initial={key:request.user.school.portal_options.get(key,True) for key in keys})
    if request.method=='POST' and form.is_valid():
        school=request.user.school;school.portal_options=form.cleaned_data;school.save(update_fields=['portal_options'])
        return redirect('portal_settings')
    return render(request,'shared/form.html',{'form':form,'title':'Portaalonderdelen — zichtbaarheid voor ouders'})
