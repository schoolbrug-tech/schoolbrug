"""Activiteiten, vrijwilligers, aanmeldingen en betaalverzoeken.
Functie: activiteitenplanner + vrijwilligers uitvragen."""
from django.db import models
from accounts.models import AppUser, School, LearningGroup
from students.models import Student


class Activity(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='activiteiten')
    groep = models.ForeignKey(LearningGroup, on_delete=models.SET_NULL, null=True, blank=True)
    groepen = models.ManyToManyField(LearningGroup,blank=True,related_name='multi_activities')
    all_day = models.BooleanField(default=False)
    ask_attendance = models.BooleanField(default=False)
    thread = models.OneToOneField('communication.MessageThread',on_delete=models.SET_NULL,null=True,blank=True,related_name='activity')
    request_id = models.UUIDField(null=True,blank=True,unique=True)
    titel = models.CharField(max_length=200)
    beschrijving = models.TextField(blank=True)
    locatie = models.CharField(max_length=200, blank=True)
    start_tijd = models.DateTimeField()
    eind_tijd = models.DateTimeField(null=True, blank=True)
    capaciteit = models.PositiveIntegerField(null=True, blank=True)
    created_by = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_tijd']
        verbose_name = 'activiteit'

    def __str__(self):
        return self.titel


class ActivitySignup(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='inschrijvingen')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='activiteiten')
    ouders = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True)
    signed_up_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('activity', 'student')]

    def __str__(self):
        return f'{self.student} -> {self.activity}'


class VolunteerRequest(models.Model):
    Vervoer = 'vervoer'
    Materiaal = 'materiaal'
    Begeleiding = 'begeleiding'
    Overig = 'overig'
    NEED_CHOICES = [(Vervoer, 'Vervoer'), (Materiaal, 'Materiaal'), (Begeleiding, 'Begeleiding'), (Overig, 'Overig')]

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='vrijwilligersvragen')
    need_type = models.CharField(max_length=20, choices=NEED_CHOICES)
    omschrijving = models.TextField(blank=True)
    aantal = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.activity}: {self.get_need_type_display()} x{self.aantal}'


class VolunteerResponse(models.Model):
    JA = 'ja'
    NEE = 'nee'
    MISSCHIEN = 'misschien'
    STATUS_CHOICES = [(JA, 'Ja'), (NEE, 'Nee'), (MISSCHIEN, 'Misschien')]

    request = models.ForeignKey(VolunteerRequest, on_delete=models.CASCADE, related_name='reacties')
    ouder = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='vrijwillersreacties')
    toezegging = models.CharField(max_length=20, choices=STATUS_CHOICES, default=JA)
    opmerking = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('request', 'ouder')]

    def __str__(self):
        return f'{self.ouder}: {self.get_toezegging_display()}'


class PaymentRequest(models.Model):
    """Betaalverzoek (historisch, niet in gebruik)."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='betaalverzoeken')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='betaalverzoeken')
    titel = models.CharField(max_length=200)
    beschrijving = models.TextField(blank=True)
    bedrag = models.DecimalField(max_digits=8, decimal_places=2)
    vervaldatum = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'betaalverzoek'

    def __str__(self):
        return f'{self.titel} - {self.bedrag}'


class AttendanceResponse(models.Model):
    activity=models.ForeignKey(Activity,on_delete=models.CASCADE,related_name='attendance')
    student=models.ForeignKey(Student,on_delete=models.CASCADE)
    guardian=models.ForeignKey(AppUser,on_delete=models.SET_NULL,null=True)
    answer=models.CharField(max_length=10,choices=[('yes','Ja'),('no','Nee'),('maybe','Misschien')])
    updated_at=models.DateTimeField(auto_now=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['activity','student'],name='one_attendance_per_child')]
