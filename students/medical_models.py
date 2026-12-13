"""Private, versioned school health information; never an administration reminder service."""
import uuid
from django.conf import settings
from django.db import models


class MedicalRecord(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='medical_records')
    data = models.JSONField(default=dict, blank=True)
    version = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    imported_legacy = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-pk']

    def __str__(self):
        return f'Gezondheidsgegeven #{self.pk}'


class MedicalRevision(models.Model):
    record = models.ForeignKey(MedicalRecord, on_delete=models.CASCADE, related_name='revisions')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    request_id = models.UUIDField(default=uuid.uuid4, unique=True)
    base_version = models.PositiveIntegerField()
    before = models.JSONField(default=dict, blank=True)
    proposed = models.JSONField(default=dict)
    status = models.CharField(max_length=12, choices=[('pending','Nog doornemen'),('accepted','Overgenomen'),('rejected','Afgewezen')], default='pending')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    review_note = models.TextField(blank=True, max_length=2000)
    school_arrangement = models.CharField(max_length=20, blank=True, choices=[('information','Alleen informatie ontvangen'),('agreed','Uitvoeringsafspraak bevestigd'),('not_agreed','Geen uitvoeringsafspraak')])
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    redacted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at','-pk']

    def __str__(self):
        return f'Medische wijziging #{self.pk}'


class MedicalAccessLog(models.Model):
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='medical_access_log')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30, choices=[('view','Gezondheid bekeken'),('open_proposal','Wijzigformulier geopend'),('propose','Voorstel ingediend'),('view_revision','Wijziging bekeken'),('accepted','Voorstel overgenomen'),('rejected','Voorstel afgewezen'),('history','Wijzigingshistorie bekeken'),('access_history','Inzageregistratie bekeken'),('legacy_view','Oorspronkelijke gegevens bekeken'),('queue','In afhandeloverzicht getoond')])
    record_id = models.PositiveBigIntegerField(null=True, blank=True)
    revision_id = models.PositiveBigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at','-pk']

    def __str__(self):
        return f'Medische toegang #{self.pk}'
