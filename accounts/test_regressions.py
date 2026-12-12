from datetime import time, timedelta

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import AppUser, LearningGroup, School, UserRoleAssignment
from students.models import Student, StudentGuardian
from absences.models import Absence
from activities.models import Activity, ActivitySignup, VolunteerRequest
from conversations.models import ConversationSlot, ConversationBooking
from communication.models import MessageThread, Message, MessageRecipient
from portal.models import Document, DocumentAcknowledgement
from agenda.models import AgendaItem, CalendarSubscription


class BoundaryTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Eigen school')
        self.other = School.objects.create(naam='Andere school')
        self.group = LearningGroup.objects.create(school=self.school, naam='A')
        self.foreign_group = LearningGroup.objects.create(school=self.other, naam='B')
        self.parent = AppUser.objects.create_user(username='ouder', school=self.school,
                                                 role='verzorger', password='TestPassword123!')
        self.teacher = AppUser.objects.create_user(username='mentor', school=self.school, role='mentor')
        UserRoleAssignment.objects.create(user=self.teacher, role='mentor', group=self.group)
        self.child = Student.objects.create(school=self.school, groep=self.group, voornaam='EigenKind')
        self.child2 = Student.objects.create(school=self.school, groep=self.group, voornaam='TweedeKind')
        StudentGuardian.objects.create(student=self.child, guardian=self.parent)
        StudentGuardian.objects.create(student=self.child2, guardian=self.parent)
        self.foreign_child = Student.objects.create(school=self.other, groep=self.foreign_group,
                                                     voornaam='GEHEIM')
        self.activity = Activity.objects.create(school=self.school, groep=self.group,
                                                titel='Uitje', start_tijd=timezone.now(), capaciteit=1)
        self.foreign_activity = Activity.objects.create(school=self.other, groep=self.foreign_group,
                                                        titel='GEHEIM', start_tijd=timezone.now())
        self.slot = ConversationSlot.objects.create(groep=self.group, mentor=self.teacher,
            datum=timezone.localdate()+timedelta(days=1), start_tijd=time(15), eind_tijd=time(15, 10))
        self.client.force_login(self.parent)

    def test_activity_list_hides_foreign_school(self):
        self.assertNotContains(self.client.get(reverse('activiteitenlijst')), 'GEHEIM')

    def test_cannot_join_foreign_activity(self):
        response = self.client.post(reverse('activity_aanmelden', args=[self.foreign_activity.pk, self.child.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertFalse(ActivitySignup.objects.exists())

    def test_get_cannot_signup(self):
        response = self.client.get(reverse('activity_aanmelden', args=[self.activity.pk, self.child.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertFalse(ActivitySignup.objects.exists())

    def test_get_cannot_book(self):
        response = self.client.get(reverse('gesprek_boeken', args=[self.slot.pk, self.child.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertFalse(ConversationBooking.objects.exists())

    def test_slot_has_only_one_active_booking(self):
        ConversationBooking.objects.create(slot=self.slot, student=self.child, ouder=self.parent)
        self.client.post(reverse('gesprek_boeken', args=[self.slot.pk, self.child2.pk]))
        self.assertEqual(ConversationBooking.objects.filter(status='geboekt').count(), 1)

    def test_absence_overview_hides_foreign_school(self):
        Absence.objects.create(student=self.foreign_child, datum=timezone.localdate())
        self.client.force_login(self.teacher)
        self.assertNotContains(self.client.get(reverse('dagoverzicht')), 'GEHEIM')

    def test_cannot_confirm_foreign_absence(self):
        absence = Absence.objects.create(student=self.foreign_child, datum=timezone.localdate())
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse('absence_bevestigen', args=[absence.pk])).status_code, 404)

    def test_parent_cannot_open_staff_portal(self):
        self.assertEqual(self.client.get(reverse('staff_portal')).status_code, 403)

    def test_invalid_absence_returns_form_error(self):
        response = self.client.post(reverse('absence_melden', args=[self.child.pk]),
                                    {'datum': 'geen datum', 'type': 'ongeldig'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Absence.objects.exists())

    def test_reply_marks_other_participants_unread(self):
        thread = MessageThread.objects.create(school=self.school, created_by=self.parent)
        MessageRecipient.objects.create(thread=thread, user=self.parent, read_at=timezone.now())
        recipient = MessageRecipient.objects.create(thread=thread, user=self.teacher, read_at=timezone.now())
        self.client.post(reverse('thread_detail', args=[thread.pk]), {'body': 'Nieuw antwoord'})
        recipient.refresh_from_db()
        self.assertIsNone(recipient.read_at)

    def test_private_messages_do_not_merge_guardians(self):
        other_parent = AppUser.objects.create_user(username='coouder', school=self.school)
        StudentGuardian.objects.create(student=self.child, guardian=other_parent)
        self.client.post(reverse('bericht_sturen', args=[self.child.pk]), {'body': 'Privé A'})
        self.client.force_login(other_parent)
        self.client.post(reverse('bericht_sturen', args=[self.child.pk]), {'body': 'Privé B'})
        self.assertEqual(MessageThread.objects.count(), 2)

    def test_verzorger_calendar_includes_schoolwide_hides_other_groups(self):
        another_group = LearningGroup.objects.create(school=self.school, naam='C')
        AgendaItem.objects.create(school=self.school, title='Schoolfeest', start_tijd=timezone.now())
        AgendaItem.objects.create(school=self.school, groep=another_group, title='GEHEIM', start_tijd=timezone.now())
        sub = CalendarSubscription.objects.create(user=self.parent)
        response = self.client.get(reverse('ical_feed', args=[sub.ics_token]))
        self.assertContains(response, 'Schoolfeest')
        self.assertNotContains(response, 'GEHEIM')

    def test_disabled_user_calendar_revoked(self):
        sub = CalendarSubscription.objects.create(user=self.parent)
        self.parent.is_active = False
        self.parent.save()
        self.assertEqual(self.client.get(reverse('ical_feed', args=[sub.ics_token])).status_code, 404)

    def test_get_cannot_acknowledge(self):
        doc = Document.objects.create(school=self.school, student=self.child, titel='Akkoord', kind='overig')
        self.assertEqual(self.client.get(reverse('accorderen', args=[doc.pk])).status_code, 405)
        self.assertFalse(DocumentAcknowledgement.objects.exists())

    def test_login_redirect_and_logout(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': 'ouder', 'password': 'TestPassword123!'})
        self.assertRedirects(response, reverse('home'))
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))

    def test_csrf_required_for_signup(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.parent)
        self.assertEqual(client.post(reverse('activity_aanmelden', args=[self.activity.pk, self.child.pk])).status_code, 403)
