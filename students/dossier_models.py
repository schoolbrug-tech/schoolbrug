"""Per-child results and private uploads, never shared through a class feed."""
from pathlib import Path
import uuid
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from accounts.files import private_upload, validate_upload


def validate_dossier_file(file):
    if file.size > 10 * 1024 * 1024:
        raise ValidationError('Gebruik een bestand van maximaal 10 MB.')
    if Path(file.name).suffix.lower() not in ('.pdf', '.jpg', '.jpeg', '.png'):
        raise ValidationError('Gebruik PDF, JPEG of PNG.')
    validate_upload(file)


class StudentResult(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='results')
    subject = models.CharField('Vak of onderdeel', max_length=100)
    title = models.CharField('Toets of opdracht', max_length=200)
    date = models.DateField('Datum', default=timezone.localdate)
    value = models.CharField('Resultaat', max_length=50)
    note = models.TextField('Toelichting voor ouders', blank=True, max_length=5000)
    created_by = models.ForeignKey('accounts.AppUser', null=True, on_delete=models.SET_NULL, related_name='+')
    updated_by = models.ForeignKey('accounts.AppUser', null=True, on_delete=models.SET_NULL, related_name='+')
    withdrawn = models.BooleanField(default=False)
    submission_key = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-pk']
        verbose_name = 'leerlingresultaat'
        verbose_name_plural = 'leerlingresultaten'
        constraints = [models.UniqueConstraint(fields=['student', 'submission_key'], name='one_result_per_submission')]

    def __str__(self):
        return f'{self.student} — {self.title}'


class DossierFile(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='dossier_files')
    result = models.ForeignKey(StudentResult, null=True, blank=True, on_delete=models.SET_NULL, related_name='files')
    title = models.CharField('Titel', max_length=200)
    description = models.TextField('Toelichting voor ouders', max_length=5000, blank=True)
    date = models.DateField('Datum', default=timezone.localdate)
    file = models.FileField(upload_to=private_upload, validators=[validate_dossier_file])
    kind = models.CharField(max_length=10, choices=[('photo', 'Foto'), ('document', 'Document')])
    original_name = models.CharField(max_length=255)
    byte_size = models.PositiveBigIntegerField(default=0)
    created_by = models.ForeignKey('accounts.AppUser', null=True, on_delete=models.SET_NULL, related_name='+')
    withdrawn = models.BooleanField(default=False)
    submission_key = models.UUIDField(default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-pk']
        verbose_name = 'kinddossierbestand'
        verbose_name_plural = 'kinddossierbestanden'
        constraints = [models.UniqueConstraint(fields=['student', 'submission_key'], name='one_dossier_file_per_submission')]

    def clean(self):
        super().clean()
        if self.result_id and self.result.student_id != self.student_id:
            raise ValidationError('Een bestand en resultaat moeten bij hetzelfde kind horen.')

    def save(self, *args, **kwargs):
        self.clean()
        if self.file and not self.file._committed:
            validate_dossier_file(self.file)
            name = Path(self.file.name.replace('\\', '/')).name
            self.original_name = ''.join(c for c in name if c.isprintable())[:255]
            self.kind = 'document'
            if Path(name).suffix.lower() in ('.jpg', '.jpeg', '.png'):
                from .photos import prepare_photo
                self.file = prepare_photo(self.file)
                self.original_name = Path(self.original_name).stem + '.jpg'
                self.kind = 'photo'
            self.byte_size = self.file.size
        super().save(*args, **kwargs)
