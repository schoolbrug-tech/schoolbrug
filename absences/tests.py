"""Tests: absenties melden + bevestigen + row-level filtering."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import AppUser, LearningGroup, School, UserRoleAssignment
from students.models import Student, StudentGuardian
from absences.models import Absence


class AbsenceTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep = LearningGroup.objects.create(school=self.school, naam='Groep 6A')
        self.ouder = AppUser.objects.create(school=self.school, username='ouder1',
                                            role='ouder', voornaam='E', achternaam='J')
        self.leerkracht = AppUser.objects.create(school=self.school, username='juf1',
                                                role='mentor', voornaam='Juf', achternaam='Janssen')
        UserRoleAssignment.objects.create(user=self.leerkracht, role='mentor', group=self.groep)
        self.kind = Student.objects.create(school=self.school, groep=self.groep,
                                           voornaam='K', achternaam='J')
        StudentGuardian.objects.create(student=self.kind, guardian=self.ouder)

    def test_ouder_meldt_absentie(self):
        self.client.force_login(self.ouder)
        resp = self.client.post(reverse('absence_melden', args=[self.kind.id]),
                                {'datum': '2026-12-10', 'type': 'ziek', 'reden': 'Koorts'})
        self.assertEqual(resp.status_code, 302)
        a = Absence.objects.get(student=self.kind)
        self.assertEqual(a.type, 'ziek')
        self.assertEqual(a.gemeld_door, self.ouder)

    def test_andere_ouder_mag_niet_melden(self):
        """Row-level filtering: ouder zonder koppeling krijgt 404."""
        andere = AppUser.objects.create(school=self.school, username='ouder2',
                                        role='ouder', voornaam='X', achternaam='Y')
        self.client.force_login(andere)
        resp = self.client.post(reverse('absence_melden', args=[self.kind.id]),
                                {'datum': '2026-12-10', 'type': 'ziek'})
        self.assertEqual(resp.status_code, 404)

    def test_leerkracht_bevestigt(self):
        a = Absence.objects.create(student=self.kind, datum='2026-12-10',
                                   type='ziek', gemeld_door=self.ouder)
        self.client.force_login(self.leerkracht)
        resp = self.client.post(reverse('absence_bevestigen', args=[a.id]))
        self.assertEqual(resp.status_code, 302)
        a.refresh_from_db()
        self.assertEqual(a.status, 'bevestigd')
        self.assertEqual(a.goedgekeurd_door, self.leerkracht)

    def test_ouder_ziet_geen_dagoverzicht(self):
        self.client.force_login(self.ouder)
        resp = self.client.get(reverse('dagoverzicht'))
        self.assertEqual(resp.status_code, 302)  # terug naar portal
