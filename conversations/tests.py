"""Tests: gespreksboeking + uniciteit per slot+kind."""
from django.test import TestCase
from django.urls import reverse
from datetime import date, time

from accounts.models import AppUser, LearningGroup, School
from students.models import Student, StudentGuardian
from conversations.models import ConversationBooking, ConversationSlot


class ConversationTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep = LearningGroup.objects.create(school=self.school, naam='Groep 6A')
        self.mentor = AppUser.objects.create(school=self.school, username='juf1',
                                             role='mentor', voornaam='Juf', achternaam='J')
        self.ouder = AppUser.objects.create(school=self.school, username='ouder1',
                                            role='ouder', voornaam='E', achternaam='J')
        self.kind = Student.objects.create(school=self.school, groep=self.groep,
                                           voornaam='K', achternaam='J')
        StudentGuardian.objects.create(student=self.kind, guardian=self.ouder)
        self.slot = ConversationSlot.objects.create(
            groep=self.groep, datum=date(2026, 12, 20),
            start_tijd=time(15, 30), eind_tijd=time(16, 0), mentor=self.mentor)

    def test_ouder_boekt_gesprek(self):
        self.client.force_login(self.ouder)
        resp = self.client.post(reverse('gesprek_boeken',
                                       args=[self.slot.id, self.kind.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(ConversationBooking.objects.count(), 1)

    def test_dubbele_boeking_wordt_geen_duplicate(self):
        ConversationBooking.objects.create(slot=self.slot, student=self.kind,
                                           ouder=self.ouder)
        self.client.force_login(self.ouder)
        self.client.post(reverse('gesprek_boeken', args=[self.slot.id, self.kind.id]))
        self.assertEqual(ConversationBooking.objects.count(), 1)

    def test_andere_groep_kan_niet_boeken(self):
        andere_groep = LearningGroup.objects.create(school=self.school, naam='Groep 3A')
        ander_kind = Student.objects.create(school=self.school, groep=andere_groep,
                                            voornaam='A', achternaam='B')
        andere_ouder = AppUser.objects.create(school=self.school, username='ouder2',
                                              role='ouder', voornaam='P', achternaam='P')
        StudentGuardian.objects.create(student=ander_kind, guardian=andere_ouder)
        self.client.force_login(andere_ouder)
        resp = self.client.post(reverse('gesprek_boeken',
                                       args=[self.slot.id, ander_kind.id]))
        self.assertEqual(ConversationBooking.objects.count(), 0)
