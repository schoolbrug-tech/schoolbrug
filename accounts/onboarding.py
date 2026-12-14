"""Server-authorized first setup and school-scoped administrator onboarding."""
import hashlib
import secrets
from datetime import timedelta
from smtplib import SMTPException

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .middleware import client_address, consume_bucket
from .models import AppUser, InstallationSetup, LearningGroup, School, SchoolYear, UserRoleAssignment
from .permissions import PORTAL_ACTIONS, default_portal_permissions
from .school_info import can_manage_school


def key_digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def require_admin(user):
    if not can_manage_school(user):
        raise PermissionDenied


def email_available(email, exclude=None):
    users = AppUser.objects.filter(email__iexact=email)
    if exclude:
        users = users.exclude(pk=exclude.pk)
    return not users.exists()


class FirstAdminForm(forms.Form):
    setup_key = forms.CharField(label='Eenmalige installatiesleutel', max_length=128,
                               widget=forms.PasswordInput)
    school = forms.CharField(label='Naam van de school', max_length=200)
    first_name = forms.CharField(label='Voornaam beheerder', max_length=100)
    last_name = forms.CharField(label='Achternaam beheerder', max_length=100)
    email = forms.EmailField(label='E-mailadres beheerder', max_length=150)
    password = forms.CharField(label='Wachtwoord', widget=forms.PasswordInput)
    password_repeat = forms.CharField(label='Herhaal wachtwoord', widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        if data.get('password') != data.get('password_repeat'):
            self.add_error('password_repeat', 'De wachtwoorden verschillen.')
        if data.get('password') and data.get('email'):
            candidate = AppUser(username=data['email'], email=data['email'],
                                voornaam=data.get('first_name', ''), achternaam=data.get('last_name', ''))
            validate_password(data['password'], candidate)
        return data


@never_cache
def first_setup(request):
    # Existing installations cannot be claimed, even when an old key is retained.
    if AppUser.objects.exists() or School.objects.exists():
        return redirect('setup_dashboard') if request.user.is_authenticated else redirect('login')
    state = InstallationSetup.objects.filter(pk=1, school__isnull=True).first()
    if not state or not state.token_digest or state.expires_at <= timezone.now():
        return render(request, 'accounts/setup_locked.html', status=403)
    form = FirstAdminForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST':
        if not consume_bucket(f'setup:{client_address(request)}', 10):
            return HttpResponse('Te veel pogingen. Probeer het over 15 minuten opnieuw.', status=429)
        if form.is_valid():
            with transaction.atomic():
                state = InstallationSetup.objects.select_for_update().get(pk=1)
                if state.school_id or AppUser.objects.exists() or School.objects.exists():
                    return redirect('login')
                if state.expires_at <= timezone.now() or not constant_time_compare(
                        state.token_digest, key_digest(form.cleaned_data['setup_key'])):
                    form.add_error('setup_key', 'De installatiesleutel is ongeldig of verlopen.')
                else:
                    data = form.cleaned_data
                    school = School.objects.create(naam=data['school'], contact_email=data['email'].lower())
                    AppUser.objects.create_user(username=data['email'].lower(), email=data['email'].lower(),
                        password=data['password'], school=school, role='beheerder', is_staff=True,
                        is_superuser=True, voornaam=data['first_name'], achternaam=data['last_name'])
                    state.school = school
                    state.token_digest = ''
                    state.save(update_fields=['school', 'token_digest'])
                    messages.success(request, 'Beheerder aangemaakt. Meld je aan met je e-mailadres en wachtwoord om de school in te richten.')
                    return redirect(f"{reverse('login')}?next={reverse('setup_dashboard')}")
    response = render(request, 'accounts/first_setup.html', {'form': form})
    response['Referrer-Policy'] = 'no-referrer'
    return response


@login_required
@never_cache
def dashboard(request):
    require_admin(request.user)
    school = request.user.school
    return render(request, 'accounts/setup_dashboard.html', {
        'groups_count': school.groepen.count(),
        'staff_count': school.gebruikers.filter(role__in=['mentor', 'leerkracht'], is_active=True).count(),
        'pupils_count': school.leerlingen.filter(actief=True).count(),
        'pending_count': school.gebruikers.filter(password__startswith='!', is_active=True, actief=True).count(),
    })


class GroupForm(forms.Form):
    name = forms.CharField(label='Groepsnaam', max_length=100)
    schoolyear = forms.ModelChoiceField(label='Schooljaar', queryset=SchoolYear.objects.none(), required=False)

    def __init__(self, *args, school, **kwargs):
        self.school=school
        super().__init__(*args, **kwargs)
        self.fields['schoolyear'].queryset = SchoolYear.objects.filter(school=school,sealed_at=None).order_by('-start_date')

    def clean(self):
        data=super().clean()
        if data.get('name') and 'schoolyear' in data:
            year=data['schoolyear']
            existing=LearningGroup.objects.filter(school=self.school,naam=data['name'],schoolyear=year).first()
            if not existing:
                legacy=LearningGroup.objects.filter(school=self.school,naam=data['name'],schoolyear=None).first()
                if legacy and year:
                    from .group_management import validate_year_change
                    try:validate_year_change(legacy,year)
                    except forms.ValidationError as exc:self.add_error('schoolyear',exc)
                if LearningGroup.objects.filter(school=self.school,naam__iexact=data['name'],schoolyear=year).exists():self.add_error('name','Deze groepsnaam bestaat al. Gebruik Bewerken voor een correctie.')
        return data


class YearForm(forms.Form):
    label = forms.CharField(label='Schooljaar (bijvoorbeeld 2026-2027)', max_length=20)
    start_date = forms.DateField(label='Begindatum', widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(label='Einddatum', widget=forms.DateInput(attrs={'type': 'date'}))

    def __init__(self, *args, school, **kwargs):
        self.school = school
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        if data.get('start_date') and data.get('end_date'):
            if data['end_date'] <= data['start_date']:
                raise forms.ValidationError('De einddatum moet na de begindatum liggen.')
            if SchoolYear.objects.filter(school=self.school, start_date__lte=data['end_date'], end_date__gte=data['start_date']).exists():
                raise forms.ValidationError('Dit schooljaar overlapt met een bestaand schooljaar.')
        if data.get('label') and SchoolYear.objects.filter(school=self.school, label=data['label']).exists():
            self.add_error('label', 'Dit schooljaar bestaat al.')
        return data


class StaffForm(forms.Form):
    email = forms.EmailField(label='E-mailadres', max_length=150)
    first_name = forms.CharField(label='Voornaam', max_length=100)
    last_name = forms.CharField(label='Achternaam', max_length=100)
    role = forms.ChoiceField(label='Rol', choices=[('leerkracht', 'Leerkracht'), ('mentor', 'Mentor')])
    groups = forms.ModelMultipleChoiceField(label='Groepen', queryset=LearningGroup.objects.none(),
                                            required=False, widget=forms.CheckboxSelectMultiple)
    permissions = forms.MultipleChoiceField(label='Toegestane functies', choices=list(PORTAL_ACTIONS.items()),
                                             required=False, widget=forms.CheckboxSelectMultiple)
    active = forms.BooleanField(label='Account actief', required=False, initial=True)

    def __init__(self, *args, school, member=None, **kwargs):
        self.member = member
        super().__init__(*args, **kwargs)
        self.fields['groups'].queryset = LearningGroup.objects.filter(school=school,schoolyear__sealed_at__isnull=True)
        if member:
            self.initial.update(email=member.email, first_name=member.voornaam, last_name=member.achternaam,
                role=member.role, groups=list(member.rollen.filter(group__school=school).values_list('group_id', flat=True)),
                permissions=member.portal_permissions, active=member.is_active and member.actief)
        else:
            self.initial['permissions'] = default_portal_permissions()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if not email_available(email, self.member):
            raise forms.ValidationError('Dit e-mailadres hoort al bij een account. Bewerk het bestaande account.')
        return email


@login_required
@never_cache
def staff_manage(request, user_id=None):
    require_admin(request.user)
    member = get_object_or_404(AppUser, pk=user_id, school=request.user.school,
                              role__in=['mentor', 'leerkracht'], is_superuser=False) if user_id else None
    form = StaffForm(request.POST if request.method == 'POST' else None, school=request.user.school, member=member)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            School.objects.select_for_update().get(pk=request.user.school_id)
            data = form.cleaned_data
            # Recheck after the school lock, including concurrent submissions.
            if not email_available(data['email'], member):
                form.add_error('email', 'Dit e-mailadres hoort al bij een account.')
            else:
                if member is None:
                    member = AppUser(school=request.user.school, username='medewerker-' + secrets.token_hex(16))
                    member.set_unusable_password()
                member.email, member.voornaam, member.achternaam = data['email'], data['first_name'], data['last_name']
                member.role, member.portal_permissions = data['role'], data['permissions']
                member.is_active = member.actief = data['active']
                member.save()
                member.rollen.all().delete()
                UserRoleAssignment.objects.bulk_create([UserRoleAssignment(user=member, role=member.role, group=g) for g in data['groups']])
                messages.success(request, 'Medewerker en rechten opgeslagen. Verstuur voor een nieuw account nog een activatielink.')
                return redirect('setup_staff')
    return render(request, 'accounts/setup_staff.html', {'form': form, 'member': member,
        'members': request.user.school.gebruikers.filter(role__in=['mentor', 'leerkracht']).order_by('achternaam', 'voornaam')})


@login_required
def groups_manage(request):
    require_admin(request.user)
    school = request.user.school
    year_action = request.POST.get('action') == 'year'
    form = GroupForm(request.POST if request.method == 'POST' and not year_action else None, school=school)
    year_form = YearForm(request.POST if request.method == 'POST' and year_action else None, school=school)
    if request.method == 'POST':
        with transaction.atomic():
            School.objects.select_for_update().get(pk=school.pk)
            if year_action and year_form.is_valid():
                SchoolYear.objects.create(school=school, **year_form.cleaned_data)
                messages.success(request, 'Schooljaar toegevoegd. Koppel groepen aan dit schooljaar voor de jaarlijkse ouderchat.')
                return redirect('setup_groups')
            if not year_action and form.is_valid():
                existing=LearningGroup.objects.filter(school=school,naam=form.cleaned_data['name'],schoolyear=form.cleaned_data['schoolyear']).first()
                legacy=LearningGroup.objects.filter(school=school,naam=form.cleaned_data['name'],schoolyear=None).first()
                if existing:pass
                elif legacy and form.cleaned_data['schoolyear']:
                    legacy.schoolyear=form.cleaned_data['schoolyear'];legacy.save(update_fields=['schoolyear'])
                    legacy.leerlingen.filter(schoolyear=None).update(schoolyear=legacy.schoolyear)
                else:
                    LearningGroup.objects.get_or_create(school=school, naam=form.cleaned_data['name'],schoolyear=form.cleaned_data['schoolyear'])
                messages.success(request, 'Groep opgeslagen. Koppel hieraan een medewerker of importeer leerlingen.')
                return redirect('setup_groups')
    return render(request, 'accounts/setup_groups.html', {'form': form, 'year_form': year_form,
        'groups': school.groepen.select_related('schoolyear').annotate(pupil_count=Count('leerlingen',distinct=True)).order_by(*LearningGroup._meta.ordering)})


@login_required
@never_cache
def invitations(request):
    from django.core.paginator import Paginator
    require_admin(request.user)
    users = request.user.school.gebruikers.filter(password__startswith='!', is_active=True, actief=True).order_by('role', 'email')
    return render(request, 'accounts/setup_invitations.html', {'page': Paginator(users, 30).get_page(request.GET.get('page'))})


@login_required
@require_POST
@never_cache
def send_invitation(request, user_id):
    require_admin(request.user)
    user = get_object_or_404(AppUser, school=request.user.school, pk=user_id, is_active=True, actief=True)
    if user.has_usable_password() or not user.email:
        raise Http404
    if not consume_bucket(f'invite:admin:{request.user.pk}', 100) or not consume_bucket(f'invite:user:{user.pk}', 3):
        messages.error(request, 'Te veel uitnodigingen verstuurd. Probeer het later opnieuw.')
        return redirect('setup_invitations')
    path = reverse('password_reset_confirm', kwargs={'uidb64': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': default_token_generator.make_token(user)})
    link = request.build_absolute_uri(path)
    try:
        sent = send_mail(f'{request.user.school.naam} — activeer SchoolBrug',
            f'De school heeft een SchoolBrug-account voor je aangemaakt. Stel zelf je wachtwoord in:\n{link}\n'
            f'Daarna meld je je aan met dit e-mailadres: {user.email}\nNiet verwacht? Neem contact op met school.',
            settings.DEFAULT_FROM_EMAIL, [user.email])
        if not sent:
            raise ValueError
    except (SMTPException, OSError, ValueError):
        messages.error(request, 'Uitnodiging niet verstuurd. Controleer de SMTP-instellingen van de server.')
    else:
        messages.success(request, 'Activatiemail verstuurd. De ontvanger stelt zelf een wachtwoord in.')
    return redirect('setup_invitations')


class SecurityCodeForm(forms.Form):
    code = forms.RegexField(r'^\d{6}$', label='Code uit de e-mail', max_length=6,
                           widget=forms.TextInput(attrs={'inputmode': 'numeric', 'autocomplete': 'one-time-code'}))


@login_required
@never_cache
def security(request):
    require_admin(request.user)
    school = request.user.school
    form = SecurityCodeForm(request.POST if request.method == 'POST' and request.POST.get('action') == 'verify' else None)
    if request.method == 'POST' and not school.login_email_code_required:
        if not consume_bucket(f'setup-security:{request.user.pk}', 10):
            return HttpResponse('Te veel pogingen. Probeer het over 15 minuten opnieuw.', status=429)
        if request.POST.get('action') == 'send':
            if not request.user.email or school.gebruikers.filter(is_active=True, actief=True, email='').exists():
                messages.error(request, 'Geef alle actieve accounts eerst een gecontroleerd e-mailadres.')
            else:
                code = f'{secrets.randbelow(1000000):06d}'
                try:
                    if not send_mail('SchoolBrug — beveiliging inschakelen', f'Je controlecode is {code}. Geldig gedurende 10 minuten.',
                                     settings.DEFAULT_FROM_EMAIL, [request.user.email]):
                        raise ValueError
                except (SMTPException, OSError, ValueError):
                    messages.error(request, 'De controlemail kon niet worden verstuurd. Controleer SMTP.')
                else:
                    request.session['setup_security'] = {'digest': salted_hmac('setup-security', code).hexdigest(),
                        'expires': (timezone.now() + timedelta(minutes=10)).timestamp(),
                        'email': request.user.email, 'user': request.user.pk, 'attempts': 0}
                    messages.success(request, 'Code verstuurd. Vul deze hieronder in om extra e-mailcodes in te schakelen.')
        elif request.POST.get('action') == 'verify' and form.is_valid():
            pending = request.session.get('setup_security', {})
            valid = (pending.get('user') == request.user.pk and pending.get('email') == request.user.email
                     and pending.get('expires', 0) > timezone.now().timestamp() and pending.get('attempts', 5) < 5)
            if valid:
                pending['attempts'] += 1
                request.session['setup_security'] = pending
            if valid and constant_time_compare(pending['digest'], salted_hmac('setup-security', form.cleaned_data['code']).hexdigest()):
                if school.gebruikers.filter(is_active=True, actief=True, email='').exists():
                    messages.error(request, 'Er zijn actieve accounts zonder e-mailadres. Werk deze eerst bij.')
                else:
                    school.login_email_code_required = True
                    school.save(update_fields=['login_email_code_required'])
                    from .login_codes import signature
                    request.session['email_code_verified'] = {'user_id': request.user.pk, 'signature': signature(request.user)}
                    request.session.pop('setup_security', None)
                    messages.success(request, 'Extra e-mailcode ingeschakeld voor alle accounts van deze school.')
                    return redirect('setup_dashboard')
            else:
                form.add_error('code', 'Code ongeldig of verlopen. Vraag zo nodig een nieuwe code aan.')
    return render(request, 'accounts/setup_security.html', {'form': form})
