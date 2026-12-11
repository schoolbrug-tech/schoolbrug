"""School-approved guardian links; never infer authority from a child's name or phone."""
import hashlib
from django import forms
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from accounts.models import AppUser,School
from students.models import Student,StudentGuardian


class EnrollmentForm(forms.Form):
    email=forms.EmailField(label='Gecontroleerd e-mailadres van ouder/verzorger')
    first_name=forms.CharField(max_length=100,label='Voornaam')
    last_name=forms.CharField(max_length=100,label='Achternaam')
    phone=forms.CharField(max_length=30,required=False,label='Telefoonnummer (optioneel contactgegeven)')
    children=forms.ModelMultipleChoiceField(queryset=Student.objects.none(),label='Kinderen van deze ouder/verzorger')
    checked=forms.BooleanField(label='De school heeft gecontroleerd dat deze persoon toegang tot deze kinderen mag krijgen.')
    def __init__(self,*args,user,**kwargs):
        super().__init__(*args,**kwargs)
        self.school=user.school
        self.fields['children'].queryset=Student.objects.filter(school=user.school,actief=True,groep__school=user.school)
    def clean_email(self):
        email=self.cleaned_data['email'].strip().lower()
        users=AppUser.objects.filter(school=self.school,email__iexact=email)
        if users.count()>1 or users.exclude(role__in=['ouder','verzorger']).exists():
            raise forms.ValidationError('Dit adres kan niet veilig aan één ouderaccount worden gekoppeld. Controleer het gebruikersbeheer.')
        return email


@transaction.atomic
def enroll(school,data):
    School.objects.select_for_update().get(pk=school.pk)
    users=AppUser.objects.filter(school=school,email__iexact=data['email'])
    if users.count()>1 or users.exclude(role__in=['ouder','verzorger']).exists():raise ValueError('Controleer eerst de bestaande accounts met dit e-mailadres.')
    parent=users.first()
    if parent and (not parent.is_active or not parent.actief):raise ValueError('Dit ouderaccount is gedeactiveerd. Controleer eerst de reden.')
    if parent is None:
        username='ouder-'+hashlib.sha256(f"{school.pk}:{data['email']}".encode()).hexdigest()[:32]
        parent=AppUser(school=school,username=username,email=data['email'],role='ouder',
            voornaam=data['first_name'],achternaam=data['last_name'],telefoon=data['phone'])
        parent.set_unusable_password();parent.save()
    for child in data['children']:
        if child.school_id!=school.pk or child.groep.school_id!=school.pk or not child.actief:raise ValueError('De leerling is niet meer beschikbaar voor deze school.')
        StudentGuardian.objects.get_or_create(student=child,guardian=parent)
    return parent


@login_required
def enrollment(request):
    if request.user.role not in ('leiding','beheerder') and not request.user.is_superuser:raise PermissionDenied
    form=EnrollmentForm(request.POST if request.method=='POST' else None,user=request.user)
    parent=None;activation_url=None
    if request.method=='POST' and form.is_valid():
        try:parent=enroll(request.user.school,form.cleaned_data)
        except ValueError as exc:form.add_error(None,str(exc))
        else:
            if not parent.has_usable_password():
                path=reverse('password_reset_confirm',kwargs={'uidb64':urlsafe_base64_encode(force_bytes(parent.pk)),
                    'token':default_token_generator.make_token(parent)})
                activation_url=request.build_absolute_uri(path)
    response=render(request,'accounts/enrollment.html',{'form':form,'parent':parent,'activation_url':activation_url})
    response['Cache-Control']='private, no-store'
    response['Referrer-Policy']='no-referrer'
    return response
