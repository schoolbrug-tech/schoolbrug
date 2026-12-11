"""Gespreksplanner: tijdvakken + boeking door ouders.
Functie: gespreksplanner met tijdslotkeuze."""
from django.db import models
from accounts.models import AppUser, LearningGroup
from students.models import Student


class ConversationSlot(models.Model):
    groep = models.ForeignKey(LearningGroup, on_delete=models.CASCADE, related_name='gesprekstijdvakken')
    datum = models.DateField()
    start_tijd = models.TimeField()
    eind_tijd = models.TimeField()
    mentor = models.ForeignKey(AppUser, on_delete=models.PROTECT, related_name='gesprekstijdvakken')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['datum', 'start_tijd']
        verbose_name = 'gesprekstijdvak'

    def __str__(self):
        return f'{self.groep} {self.datum} {self.start_tijd:%H:%M}-{self.eind_tijd:%H:%M}'


class ConversationBooking(models.Model):
    slot = models.ForeignKey(ConversationSlot, on_delete=models.CASCADE, related_name='boekingen')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='gesprekken')
    ouder = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='gesprekboekingen')
    status = models.CharField(max_length=20, default='geboekt')  # geboekt/bevestigd/geannuleerd
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('slot', 'student')]  # één boeking per kind per tijdvak
        verbose_name = 'gespreksboeking'
        constraints = [models.UniqueConstraint(fields=['slot'], condition=~models.Q(status='geannuleerd'), name='one_active_booking_per_slot')]

    def __str__(self):
        return f'{self.ouder} boekt {self.student} — {self.slot}'
