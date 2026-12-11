"""Tests: documenten + digitale accord met row-level filtering (fase 2)."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import AppUser, LearningGroup, School
from students.models import Student, StudentGuardian

from .models import Document, DocumentAcknowledgement


class DocumentTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep = LearningGroup.objects.create(school=self.school, naam='Groep 6A')
        self.ouder = AppUser.objects.create(
            school=self.school, username='ouder1', role='ouder',
            voornaam='E', achternaam='J')
        self.andere_ouder = AppUser.objects.create(
            school=self.school, username='ouder2', role='ouder',
            voornaam='X', achternaam='Y')
        self.kind = Student.objects.create(school=self.school, groep=self.groep,
                                           voornaam='K', achternaam='J')
        StudentGuardian.objects.create(student=self.kind, guardian=self.ouder)
        self.doc = Document.objects.create(school=self.school, student=self.kind,
                                           kind='OPP', titel='OPDrachten 2026-2027')

    def test_ouder_ziet_eigen_document(self):
        self.client.force_login(self.ouder)
        resp = self.client.get(reverse('documenten'))
        self.assertContains(resp, 'OPDrachten')

    def test_ouder_accordeert(self):
        self.client.force_login(self.ouder)
        resp = self.client.post(reverse('accorderen', args=[self.doc.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(DocumentAcknowledgement.objects.count(), 1)

    def test_andere_ouder_mag_niet_accorderen(self):
        """Row-level filtering: ouder zonder koppeling krijgt 404."""
        self.client.force_login(self.andere_ouder)
        resp = self.client.post(reverse('accorderen', args=[self.doc.id]))
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(DocumentAcknowledgement.objects.count(), 0)

    def test_dubbel_accorderen_geen_duplicate(self):
        DocumentAcknowledgement.objects.create(document=self.doc, ouder=self.ouder)
        self.client.force_login(self.ouder)
        self.client.post(reverse('accorderen', args=[self.doc.id]))
        self.assertEqual(DocumentAcknowledgement.objects.count(), 1)
