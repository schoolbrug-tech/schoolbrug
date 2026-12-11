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
    return render(request,'students/profile.html',{'student':student})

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
    require_action(request.user,'view_pupils')
    require_action(request.user,'manage_pupils')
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
        # Old files are retained for controlled maintenance/back-up retention, not immediately purged.
        student.photo='' if form.cleaned_data['remove'] else form.cleaned_data['photo']
        student.save(update_fields=['photo','updated_at'])
        return redirect('student_profile',student_id=student.pk)
    return render(request,'shared/form.html',{'form':form,'title':f'Profielfoto van {student.voornaam}'})
