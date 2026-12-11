"""Absenties: ouders melden, leerkracht bevestigt/bewerkt.
Functie: centrale absentie-administratie."""
from django.db import models
from accounts.models import AppUser
from students.models import Student


class Absence(models.Model):
    ZIEK = 'ziek'
    GECERTIFICEERD = 'gecertificeerd_ziek'
    ANDERS = 'anders'
    TE_LAAT = 'te_laat'
    VRIJSTELLING = 'vrijstelling'
    TYPE_CHOICES = [
        (ZIEK, 'Ziek'),
        (GECERTIFICEERD, 'Gecertificeerd ziek'),
        (ANDERS, 'Anders'),
        (TE_LAAT, 'Te laat'),
        (VRIJSTELLING, 'Vrijstelling'),
    ]
    STATUS_CHOICES = [
        ('gemeld', 'Gemeld'),
        ('bevestigd', 'Bevestigd'),
        ('gewijzigd', 'Gewijzigd'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='absenties')
    datum = models.DateField()
    eind_datum = models.DateField(null=True, blank=True)
    start_tijd = models.TimeField(null=True, blank=True)
    eind_tijd = models.TimeField(null=True, blank=True)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=ZIEK)
    reden = models.TextField(blank=True)
    gemeld_door = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, related_name='gemelde_absenties')
    goedgekeurd_door = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='bevestigde_absenties')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='gemeld')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('student', 'datum')]
        verbose_name = 'absentie'
        verbose_name_plural = 'absenties'
        ordering = ['-datum']

    def __str__(self):
        return f'{self.student} {self.datum} — {self.get_type_display()}'
