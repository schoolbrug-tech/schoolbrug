"""Accounts: school, gebruiker (AppUser) en rollen.
Functie: één login voor ouders/leerkrachten, rollen, stiltemodus."""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.exceptions import ValidationError
from .permissions import default_portal_permissions, PORTAL_ACTIONS
from .files import private_upload
from .school_logo import validate_logo, prepare_logo


class School(models.Model):
    naam = models.CharField(max_length=200)
    login_email_code_required = models.BooleanField(default=False,verbose_name='Extra e-mailcode bij aanmelden vereist')
    absenties_melden_ouders = models.BooleanField(default=True)
    privacy_bewerken_ouders = models.BooleanField(default=True)
    kvknummer = models.CharField(max_length=12, blank=True)
    adres = models.TextField(blank=True)
    postcode = models.CharField(max_length=12, blank=True)
    plaats = models.CharField(max_length=100, blank=True)
    contact_email = models.EmailField(blank=True)
    telefoon = models.CharField(max_length=30, blank=True)
    website = models.URLField(blank=True)
    algemene_informatie = models.TextField(blank=True, max_length=5000)
    openingstijden = models.TextField(blank=True, max_length=3000)
    logo = models.ImageField(upload_to=private_upload, validators=[validate_logo], blank=True)
    email_domein = models.CharField(max_length=100, blank=True)
    locale = models.CharField(max_length=10, default='nl')
    actief = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'school'
        verbose_name_plural = 'scholen'

    def __str__(self):
        return self.naam

    def save(self, *args, **kwargs):
        if self.logo and not self.logo._committed:
            self.logo = prepare_logo(self.logo)
        super().save(*args, **kwargs)


class InstallationSetup(models.Model):
    """One server-authorized claim; a consumed key cannot reopen installation."""
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    token_digest = models.CharField(max_length=64, blank=True)
    expires_at = models.DateTimeField()
    school = models.ForeignKey(School, null=True, blank=True, on_delete=models.PROTECT)


class SchoolYear(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='jaren')
    label = models.CharField(max_length=20)  # bv. 2026-2027
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        unique_together = [('school', 'label')]

    def __str__(self):
        return self.label


class LearningGroup(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='groepen')
    naam = models.CharField(max_length=100)  # bv. Groep 6A
    parent_chat_mode = models.CharField(max_length=20, choices=[('off','Uitgeschakeld'),('parents_only','Alleen ouders/verzorgers')], default='parents_only')
    schoolyear = models.ForeignKey(SchoolYear, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('school', 'naam')]
        verbose_name = 'groep'
        verbose_name_plural = 'groepen'

    def __str__(self):
        return self.naam


class AppUser(AbstractUser):
    """Eigen user-model: ouder, leerkracht, mentor, leiding, beheerder."""
    ROLE_OUDER = 'ouder'
    ROLE_VERZORGER = 'verzorger'
    ROLE_LEERKRACHT = 'leerkracht'
    ROLE_MENTOR = 'mentor'
    ROLE_LEIDING = 'leiding'
    ROLE_BEHEERDER = 'beheerder'
    ROLE_CHOICES = [
        (ROLE_OUDER, 'Ouder/verzorger'),
        (ROLE_VERZORGER, 'Verzorger'),
        (ROLE_LEERKRACHT, 'Leerkracht'),
        (ROLE_MENTOR, 'Mentor'),
        (ROLE_LEIDING, 'Leiding'),
        (ROLE_BEHEERDER, 'Beheerder'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='gebruikers')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_OUDER)
    portal_permissions = models.JSONField(default=default_portal_permissions, blank=True)
    voornaam = models.CharField(max_length=100)
    achternaam = models.CharField(max_length=100)
    telefoon = models.CharField(max_length=30, blank=True)
    taalpref = models.CharField(max_length=10, default='nl')
    stiltemodus = models.JSONField(default=dict, blank=True)  # {quiet_start, quiet_end, dagen}
    actief = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'gebruiker'
        verbose_name_plural = 'gebruikers'
        unique_together = [('school', 'username')]

    def clean(self):
        super().clean()
        if not isinstance(self.portal_permissions,list) or any(value not in PORTAL_ACTIONS for value in self.portal_permissions):
            raise ValidationError({'portal_permissions':'Kies geldige portaalrechten.'})

    def get_full_name(self):
        return f"{self.voornaam} {self.achternaam}".strip() or self.username

    def __str__(self):
        return f'{self.voornaam} {self.achternaam} ({self.get_role_display()})'


class UserRoleAssignment(models.Model):
    """Meerdere rollen per gebruiker; mentor/leerkracht gekoppeld aan groep(en)."""
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='rollen')
    role = models.CharField(max_length=20, choices=AppUser.ROLE_CHOICES)
    group = models.ForeignKey(LearningGroup, on_delete=models.CASCADE, null=True, blank=True)

    def clean(self):
        super().clean()
        if self.group_id and self.user_id and self.group.school_id != self.user.school_id:
            raise ValidationError('Medewerker en groep moeten bij dezelfde school horen.')

    class Meta:
        unique_together = [('user', 'role', 'group')]

    def __str__(self):
        return f'{self.user} — {self.role}' + (f' @ {self.group}' if self.group else '')


class UserDevice(models.Model):
    """Apparaatregistratie voor pushnotificaties (fase 1)."""
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='apparaten')
    push_token = models.TextField(blank=True)
    browser_info = models.TextField(blank=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} — {self.browser_info[:40]}'


class LoginRateBucket(models.Model):
    key = models.CharField(max_length=64, unique=True)
    window_start = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)

class AuditEvent(models.Model):
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True)
    actor = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True)
    route = models.CharField(max_length=150)
    target_ids = models.JSONField(default=dict)
    status_code = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        ordering = ['-created_at']


class LoginEmailChallenge(models.Model):
    user=models.OneToOneField(AppUser,on_delete=models.CASCADE)
    token=models.CharField(max_length=64,unique=True)
    code_digest=models.CharField(max_length=64)
    auth_signature=models.CharField(max_length=64)
    expires_at=models.DateTimeField()
    attempts=models.PositiveSmallIntegerField(default=0)
