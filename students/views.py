"""Privacyvoorkeuren: ouder stelt zelf in (privacyvoorkeuren)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.access import children_for
from .models import PrivacyPreference, Student


@login_required
def privacy_instellingen(request, student_id):
    student = get_object_or_404(
        children_for(request.user), id=student_id)
    if not request.user.school.privacy_bewerken_ouders:
        messages.error(request, 'De school heeft het wijzigen van privacyvoorkeuren uitgezet.')
        return redirect('parent_portal')
    privacy, _ = PrivacyPreference.objects.get_or_create(student=student)
    if request.method == 'POST':
        value = request.POST.get('foto_sharing', privacy.foto_sharing)
        if value not in dict(PrivacyPreference.VISIBILITY_CHOICES):
            messages.error(request, 'Kies een geldige privacyvoorkeur.')
            return render(request, 'privacy/settings.html', {'student': student, 'privacy': privacy})
        privacy.foto_sharing = value
        privacy.naam_publicatie = request.POST.get('naam_publicatie') == 'on'
        privacy.email_contact = request.POST.get('email_contact') == 'on'
        privacy.save()
        messages.success(request, 'Privacyvoorkeuren opgeslagen.')
        return redirect('parent_portal')
    return render(request, 'privacy/settings.html',
                  {'student': student, 'privacy': privacy})



def profile_students(user):
    from accounts.access import is_staff,children_for,students_for_staff
    from accounts.permissions import require_action
    if is_staff(user):
        require_action(user,'view_pupils')
        return students_for_staff(user)
    return children_for(user)

@login_required
def student_profile(request,student_id):
    student=get_object_or_404(profile_students(request.user).select_related('groep','school'),pk=student_id)
    from .models import StudentGuardian
    from accounts.permissions import can
    links=StudentGuardian.objects.filter(student=student, guardian__school=student.school,
        guardian__role__in=['ouder','verzorger'],guardian__is_active=True,guardian__actief=True).select_related('guardian')
    from accounts.access import is_staff
    if not is_staff(request.user):
        links=links.filter(guardian=request.user)
    response=render(request,'students/profile.html',{'student':student,'contact_links':links,
        'can_medical':(not is_staff(request.user) and request.user.school.portal_options.get('medical',True)) or (is_staff(request.user) and can(request.user,'view_medical')),
        'can_edit_profile':can_edit_profile(request.user) and can(request.user,'manage_pupils'),
        'can_edit_contacts':can_edit_profile(request.user) and can(request.user,'manage_contacts')})
    response['Cache-Control']='private, no-store'
    return response

@login_required
def student_photo(request,student_id):
    from accounts.files import private_response
    student=get_object_or_404(profile_students(request.user).exclude(photo=''),pk=student_id)
    return private_response(student.photo,inline=True)

@login_required
def edit_student_photo(request,student_id):
    from django import forms
    from accounts.access import students_for_staff
    from accounts.permissions import require_action
    from .photos import validate_avatar
    require_profile_editor(request.user,'manage_pupils')
    student=get_object_or_404(students_for_staff(request.user),pk=student_id)
    class PhotoForm(forms.Form):
        photo=forms.FileField(label='Profielfoto (JPEG/PNG, maximaal 3 MB)',validators=[validate_avatar],required=False)
        remove=forms.BooleanField(label='Bestaande profielfoto verwijderen',required=False)
        checked=forms.BooleanField(label='Ik heb het doel en de geldende afspraken voor deze profielfoto gecontroleerd.')
        def clean(self):
            data=super().clean()
            if data.get('photo') and data.get('remove'): raise forms.ValidationError('Kies een nieuwe foto of verwijderen.')
            if not data.get('photo') and not data.get('remove'): raise forms.ValidationError('Kies een foto of verwijderen.')
            return data
    form=PhotoForm(request.POST if request.method=='POST' else None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        # Student.save removes a replaced photo only after a successful database commit.
        student.photo='' if form.cleaned_data['remove'] else form.cleaned_data['photo']
        student.save(update_fields=['photo','updated_at'])
        return redirect('student_profile',student_id=student.pk)
    return render(request,'shared/form.html',{'form':form,'title':f'Profielfoto van {student.voornaam}'})


def can_edit_profile(user):
    return user.role in ('leerkracht','mentor','beheerder') or user.is_superuser


def require_profile_editor(user, action):
    from django.core.exceptions import PermissionDenied
    from accounts.permissions import require_action
    if not can_edit_profile(user):
        raise PermissionDenied
    require_action(user,'view_pupils')
    require_action(user,action)


@login_required
def edit_student_details(request,student_id):
    from django import forms
    from accounts.access import students_for_staff
    require_profile_editor(request.user,'manage_pupils')
    student=get_object_or_404(students_for_staff(request.user),pk=student_id)
    class StudentForm(forms.ModelForm):
        class Meta:
            model=Student
            fields=['voornaam','achternaam','geboortedatum','leerlingnummer']
            widgets={'geboortedatum':forms.DateInput(format='%Y-%m-%d',attrs={'type':'date'})}
    from accounts.portal_features import snapshot,record_change
    before=snapshot(student,['voornaam','achternaam','geboortedatum','leerlingnummer'])
    form=StudentForm(request.POST if request.method=='POST' else None,instance=student)
    if request.method=='POST' and form.is_valid():
        person=form.save()
        record_change(request,'Leerlinggegevens gewijzigd',before,snapshot(person,['voornaam','achternaam','geboortedatum','leerlingnummer']),student=student)
        messages.success(request,'Leerlinggegevens opgeslagen.')
        return redirect('student_profile',student_id=student.pk)
    response=render(request,'shared/form.html',{'form':form,'title':'Leerlinggegevens wijzigen'})
    response['Cache-Control']='private, no-store'
    return response


@login_required
def edit_guardian_contact(request,student_id,guardian_id):
    from django import forms
    from accounts.models import AppUser
    from accounts.access import students_for_staff
    from .models import StudentGuardian
    require_profile_editor(request.user,'manage_contacts')
    student=get_object_or_404(students_for_staff(request.user),pk=student_id)
    link=get_object_or_404(StudentGuardian,student=student,guardian_id=guardian_id,
        guardian__school=request.user.school,guardian__role__in=['ouder','verzorger'],
        guardian__is_active=True,guardian__actief=True)
    class ContactForm(forms.ModelForm):
        class Meta:
            model=AppUser
            fields=['voornaam','achternaam','email','adres','postcode','plaats','telefoon']
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.fields['voornaam'].required=True
            self.fields['achternaam'].required=True
            self.fields['email'].required=True
            # The address is also an authentication and password recovery destination.
            self.fields['email'].disabled=(request.user.role!='beheerder' and not request.user.is_superuser) or request.user.school.login_email_code_required
            self.fields['email'].help_text='Dit is ook het inlogadres. Alleen de beheerder kan dit hier wijzigen, wanneer extra e-mailcodes uitstaan.'
        def clean_email(self):
            value=self.cleaned_data['email'].strip()
            if value.casefold()!=self.instance.email.casefold() and AppUser.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Dit e-mailadres is al aan een ander account gekoppeld.')
            return value
    from accounts.portal_features import snapshot,record_change
    before=snapshot(link.guardian)
    form=ContactForm(request.POST if request.method=='POST' else None,instance=link.guardian)
    if request.method=='POST' and form.is_valid():
        # Save only these contact fields; roles, password and links are never editable here.
        person=form.save(commit=False)
        person.save(update_fields=list(ContactForm.Meta.fields))
        record_change(request,'Contactgegevens gewijzigd',before,snapshot(person),subject=person,student=student)
        messages.success(request,'Contactgegevens opgeslagen. Deze wijziging geldt voor dit ouderaccount bij alle gekoppelde kinderen.')
        return redirect('student_profile',student_id=student.pk)
    response=render(request,'shared/form.html',{'form':form,'title':'Contactgegevens van verzorger wijzigen'})
    response['Cache-Control']='private, no-store'
    return response
