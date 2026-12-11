"""Tests: activiteiten aanmelden met capaciteit + rij-filtering."""
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AppUser, LearningGroup, School
from students.models import Student, StudentGuardian
from activities.models import Activity, ActivitySignup


class ActivityTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep = LearningGroup.objects.create(school=self.school, naam='Groep 5A')
        self.ouder = AppUser.objects.create(school=self.school, username='ouder1',
                                            role='ouder', voornaam='E', achternaam='J')
        self.kind = Student.objects.create(school=self.school, groep=self.groep,
                                           voornaam='K', achternaam='J')
        StudentGuardian.objects.create(student=self.kind, guardian=self.ouder)
        self.activiteit = Activity.objects.create(
            school=self.school, groep=self.groep, titel='Uitje',
            start_tijd=timezone.now(), capaciteit=1)

    def test_ouder_meldt_kind_aan(self):
        self.client.force_login(self.ouder)
        resp = self.client.post(reverse('activity_aanmelden',
                                       args=[self.activiteit.id, self.kind.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(ActivitySignup.objects.count(), 1)

    def test_activiteit_vol(self):
        """Capaciteitscheck: tweede kind kan niet meer aan."""
        kind2 = Student.objects.create(school=self.school, groep=self.groep,
                                       voornaam='Tweede', achternaam='K')
        ouder2 = AppUser.objects.create(school=self.school, username='ouder2',
                                        role='ouder', voornaam='P', achternaam='P')
        StudentGuardian.objects.create(student=kind2, guardian=ouder2)
        ActivitySignup.objects.create(activity=self.activiteit, student=self.kind)
        self.client.force_login(ouder2)
        resp = self.client.post(reverse('activity_aanmelden',
                                       args=[self.activiteit.id, kind2.id]))
        self.assertEqual(ActivitySignup.objects.count(), 1)  # niet aangemeld

    def test_andere_ouder_mag_niet_aanmelden(self):
        vreemde = AppUser.objects.create(school=self.school, username='ouder9',
                                         role='ouder', voornaam='V', achternaam='V')
        self.client.force_login(vreemde)
        resp = self.client.post(reverse('activity_aanmelden',
                                       args=[self.activiteit.id, self.kind.id]))
        self.assertEqual(resp.status_code, 404)
