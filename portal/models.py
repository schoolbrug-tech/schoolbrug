"""Portaal: documenten + digitale accord (OPP/OSO accorderen)."""
from django.db import models
from accounts.files import private_upload, validate_upload

from accounts.models import AppUser, School
from students.models import Student


class Document(models.Model):
    OPP = 'OPP'
    OSO = 'OSO'
    VERLOF = 'verlofverzoek'
    OVERIG = 'overig'
    KIND_CHOICES = [(OPP, 'OPP'), (OSO, 'OSO'), (VERLOF, 'Verlofverzoek'), (OVERIG, 'Overig')]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='documenten')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='documenten')
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    titel = models.CharField(max_length=200)
    file = models.FileField(upload_to=private_upload, validators=[validate_upload], blank=True)
    storage_key = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'document'

    def __str__(self):
        return f'{self.titel} ({self.student})'


class DocumentAcknowledgement(models.Model):
    """Digitale akkoordbevestiging door ouder (accorderen met één klik)."""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='accorden')
    ouder = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='accorden')
    akkoord = models.BooleanField(default=True)
    signed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('document', 'ouder')]
        verbose_name = 'accord'

    def __str__(self):
        return f'{self.ouder} accordeer {self.document.titel}'
