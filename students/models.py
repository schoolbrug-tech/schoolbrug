"""Leerlingen, ouderkoppeling en privacyvoorkeuren.
Functie: kind- en contactinformatie, privacyvoorkeuren beheren door ouders."""
from django.db import models
from django.core.exceptions import ValidationError
from accounts.models import AppUser, LearningGroup
from accounts.files import private_upload
from .photos import validate_avatar
from .dossier_models import StudentResult, DossierFile
from .medical_models import MedicalRecord, MedicalRevision, MedicalAccessLog


class Student(models.Model):
    school = models.ForeignKey('accounts.School', on_delete=models.CASCADE, related_name='leerlingen')
    groep = models.ForeignKey(LearningGroup, on_delete=models.PROTECT, related_name='leerlingen')
    schoolyear = models.ForeignKey('accounts.SchoolYear', on_delete=models.SET_NULL, null=True)
    leerlingnummer = models.CharField(max_length=30, blank=True)
    voornaam = models.CharField(max_length=100)
    achternaam = models.CharField(max_length=100)
    photo = models.FileField(upload_to=private_upload,validators=[validate_avatar],blank=True)
    geboortedatum = models.DateField(null=True, blank=True)
    medische_info = models.JSONField(default=dict, blank=True)
    notities = models.TextField(blank=True)
    actief = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self,*args,**kwargs):
        from django.db import transaction
        old_name = None
        writing_photo = kwargs.get('update_fields') is None or 'photo' in kwargs['update_fields']
        if self.pk and writing_photo:
            old_name = type(self).objects.filter(pk=self.pk).values_list('photo', flat=True).first()
        if self.photo and not self.photo._committed:
            from .photos import prepare_photo
            self.photo = prepare_photo(self.photo,avatar=True)
        super().save(*args,**kwargs)
        if old_name and old_name != self.photo.name:
            storage = self._meta.get_field('photo').storage
            def remove_replaced_photo():
                # Defer deletion until commit; a rollback must retain the current photo.
                if not type(self).objects.filter(photo=old_name).exists():
                    try:
                        storage.delete(old_name)
                    except OSError:
                        import logging
                        logging.getLogger(__name__).exception('Oude leerlingfoto kon niet worden verwijderd.')
            transaction.on_commit(remove_replaced_photo)

    def clean(self):
        super().clean()
        if self.groep_id and self.school_id and self.groep.school_id != self.school_id:
            raise ValidationError('Leerling en groep moeten bij dezelfde school horen.')

    class Meta:
        verbose_name = 'leerling'
        verbose_name_plural = 'leerlingen'

    def __str__(self):
        return f'{self.voornaam} {self.achternaam} ({self.groep})'


class StudentGuardian(models.Model):
    """Koppeling leerling-ouder: meerdere ouders per kind, meerdere kinderen per ouder."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='verzorgers')
    guardian = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='kinderen')
    is_primary = models.BooleanField(default=False)
    mag_afwezig_melden = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        if self.student_id and self.guardian_id and self.student.school_id != self.guardian.school_id:
            raise ValidationError('Leerling en ouder moeten bij dezelfde school horen.')

    class Meta:
        unique_together = [('student', 'guardian')]
        verbose_name = 'ouderkoppeling'

    def __str__(self):
        return f'{self.guardian} ↔ {self.student}'


class PrivacyPreference(models.Model):
    """Wat ouders zelf instellen (privacyvoorkeuren)."""
    NIEEMAND = 'niemand'
    DOCENTEN = 'docenten'
    Alle_OUDERS = 'alle_ouders'
    PUBLIC = 'publiek'
    VISIBILITY_CHOICES = [
        (NIEEMAND, 'Niemand'),
        (DOCENTEN, 'Alleen docenten'),
        (Alle_OUDERS, 'Alle ouders'),
        (PUBLIC, 'Publiek'),
    ]

    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name='privacy')
    foto_sharing = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default=NIEEMAND)
    naam_publicatie = models.BooleanField(default=False)
    email_contact = models.BooleanField(default=True)
    gps_locatie = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Privacy {self.student}'


class EmergencyContact(models.Model):
    student=models.ForeignKey(Student,on_delete=models.CASCADE,related_name='emergency_contacts')
    name=models.CharField('Naam',max_length=150)
    relationship=models.CharField('Relatie tot kind',max_length=100)
    phone=models.CharField('Telefoonnummer',max_length=30)
    priority=models.PositiveSmallIntegerField('Volgorde',default=1)
    active=models.BooleanField('Actief',default=True)
    updated_at=models.DateTimeField(auto_now=True)
    class Meta:
        ordering=['priority','name','pk']
