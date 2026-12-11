"""Agenda + iCal-feed voor synchronisatie (agenda synchroniseren)."""
import secrets

from django.db import models

from accounts.models import AppUser, LearningGroup, School


def nieuwe_token():
    return secrets.token_urlsafe(32)


class AgendaItem(models.Model):
    AGENDA = 'agenda_item'
    AFSPRAAK = 'afspraak'
    ACTIVITEIT = 'activiteit'
    KIND_CHOICES = [(AGENDA, 'Agenda-item'), (AFSPRAAK, 'Afspraak'), (ACTIVITEIT, 'Activiteit')]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='agenda')
    groep = models.ForeignKey(LearningGroup, on_delete=models.SET_NULL, null=True, blank=True)
    locatie = models.CharField(max_length=200,blank=True)
    all_day = models.BooleanField(default=False)
    cancelled = models.BooleanField(default=False)
    external_source = models.CharField(max_length=120,blank=True)
    external_uid = models.CharField(max_length=255,blank=True)
    title = models.CharField(max_length=200)
    beschrijving = models.TextField(blank=True)
    start_tijd = models.DateTimeField()
    eind_tijd = models.DateTimeField(null=True, blank=True)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=AGENDA)
    created_by = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_tijd']
        verbose_name = 'agenda-item'
        constraints=[models.UniqueConstraint(fields=['school','external_source','external_uid'],condition=~models.Q(external_uid=''),name='unique_external_calendar_event')]

    def __str__(self):
        return self.title


class CalendarSubscription(models.Model):
    """Persoonlijke iCal-feed met geheime token (eigen agenda sync)."""
    user = models.OneToOneField(AppUser, on_delete=models.CASCADE, related_name='agenda_feed')
    ics_token = models.CharField(max_length=64, unique=True, default=nieuwe_token)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'iCal-feed {self.user}'


class CalendarReadState(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE)
    event_uid = models.CharField(max_length=80)
    version = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'event_uid'], name='unique_calendar_read_state')]
