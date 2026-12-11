"""Tests: row-level filtering + privacy.
"""
from django.test import TestCase
from django.urls import reverse

from accounts.models import AppUser, LearningGroup, School
from students.models import Student, StudentGuardian, PrivacyPreference


class PortalTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep = LearningGroup.objects.create(school=self.school, naam='Groep 6A')
        self.ouder1 = AppUser.objects.create(
            school=self.school, username='ouder1', role='ouder',
            voornaam='Emma', achternaam='Jansen')
        self.ouder2 = AppUser.objects.create(
            school=self.school, username='ouder2', role='ouder',
            voornaam='Piet', achternaam='Peten')
        self.kind1 = Student.objects.create(school=self.school, groep=self.groep,
                                            voornaam='Kind1', achternaam='Jansen')
        self.kind2 = Student.objects.create(school=self.school, groep=self.groep,
                                            voornaam='Kind2', achternaam='Peten')
        StudentGuardian.objects.create(student=self.kind1, guardian=self.ouder1, is_primary=True)
        StudentGuardian.objects.create(student=self.kind2, guardian=self.ouder2, is_primary=True)

    def test_ouder_ziet_alleen_eigen_kind(self):
        """Gouden toegangsregel: ouder1 ziet alleen kind1, niet kind2."""
        self.client.force_login(self.ouder1)
        resp = self.client.get(reverse('parent_portal'))
        content = resp.content.decode()
        self.assertContains(resp, 'Kind1')
        self.assertNotContains(resp, 'Kind2')

    def test_andere_ouder_ziet_andere_kinderen(self):
        self.client.force_login(self.ouder2)
        resp = self.client.get(reverse('parent_portal'))
        self.assertContains(resp, 'Kind2')
        self.assertNotContains(resp, 'Kind1')

    def test_niet_ingelogd_gaat_naar_login(self):
        resp = self.client.get(reverse('parent_portal'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('login', resp.url)


class PrivacyTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep = LearningGroup.objects.create(school=self.school, naam='Groep 6A')
        self.ouder = AppUser.objects.create(school=self.school, username='ouder1',
                                            role='ouder', voornaam='E', achternaam='J')
        self.kind = Student.objects.create(school=self.school, groep=self.groep,
                                           voornaam='K', achternaam='J')
        StudentGuardian.objects.create(student=self.kind, guardian=self.ouder)

    def test_privacy_instellen(self):
        self.client.force_login(self.ouder)
        resp = self.client.post(reverse('privacy_settings', args=[self.kind.id]),
                                {'foto_sharing': 'docenten',
                                 'naam_publicatie': 'on'})
        self.assertEqual(resp.status_code, 302)
        privacy = PrivacyPreference.objects.get(student=self.kind)
        self.assertEqual(privacy.foto_sharing, 'docenten')
        self.assertTrue(privacy.naam_publicatie)

    def test_andere_ouder_kan_niet_instellen(self):
        """Een ouder zonder koppeling mag geen privacy instellen."""
        andere = AppUser.objects.create(school=self.school, username='ouder2',
                                        role='ouder', voornaam='X', achternaam='Y')
        self.client.force_login(andere)
        resp = self.client.get(reverse('privacy_settings', args=[self.kind.id]))
        self.assertEqual(resp.status_code, 404)
