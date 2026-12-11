from datetime import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts import test_regressions as regression
from agenda.models import AgendaItem, CalendarReadState, CalendarSubscription
from agenda.read_state import unseen_count
from communication.models import Message, MessageRecipient, MessageThread


class UnreadTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def test_message_unread_state_is_personal_and_clears_only_when_opened(self):
        thread = MessageThread.objects.create(school=self.school, groep=self.group, kind='chat')
        Message.objects.create(thread=thread, sender=self.teacher, body='Nieuw bericht')
        MessageRecipient.objects.create(thread=thread, user=self.parent)
        MessageRecipient.objects.create(thread=thread, user=self.teacher, read_at=timezone.now())
        response = self.client.get(reverse('inbox'))
        self.assertEqual(response.context['unread_count'], 1)
        self.assertContains(response, 'thread-row thread-unread')
        self.assertContains(response, 'Ongelezen')
        self.assertIsNone(thread.ontvangers.get(user=self.parent).read_at)
        self.client.force_login(self.teacher)
        response = self.client.get(reverse('inbox'))
        self.assertContains(response, 'thread-row thread-read')
        self.assertEqual(response.context['unread_count'], 0)
        self.client.force_login(self.parent)
        response = self.client.get(reverse('thread_detail', args=[thread.pk]))
        self.assertEqual(response.context['unread_count'], 0)
        self.assertContains(self.client.get(reverse('inbox')), 'thread-row thread-read')
        self.client.force_login(self.teacher)
        self.client.post(reverse('thread_detail', args=[thread.pk]), {'body': 'Nog een bericht'})
        self.client.force_login(self.parent)
        response = self.client.get(reverse('inbox'))
        self.assertEqual(response.context['unread_count'], 1)
        self.assertContains(response, 'thread-row thread-unread')

    def test_calendar_seen_state_persists_per_user_and_changes_reappear(self):
        self.assertEqual(unseen_count(self.parent), 1)  # Only the authorized activity.
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['agenda_unread_count'], 1)
        response = self.client.get(reverse('agenda_lijst_placeholder'))
        self.assertEqual(response.context['agenda_unread_count'], 0)
        self.assertContains(response, 'Nieuw / gewijzigd')
        self.assertEqual(unseen_count(self.parent), 0)
        self.assertEqual(unseen_count(self.teacher), 1)
        # A fresh request/device uses the same stored state.
        self.assertEqual(self.client.get(reverse('home')).context['agenda_unread_count'], 0)
        self.activity.titel = 'Gewijzigde activiteit'
        self.activity.save()
        self.assertEqual(unseen_count(self.parent), 1)
        self.client.get(reverse('agenda_lijst_placeholder'))
        self.assertEqual(unseen_count(self.parent), 0)
        self.assertEqual(CalendarReadState.objects.filter(user=self.parent).count(), 1)

    def test_month_only_marks_displayed_events_and_feed_does_not_clear_badge(self):
        self.activity.delete()
        for month in [12, 1]:
            AgendaItem.objects.create(school=self.school, groep=self.group, title=f'Maand {month}',
                start_tijd=timezone.make_aware(datetime(2026 if month == 12 else 2027, month, 18, 12)))
        self.assertEqual(unseen_count(self.parent), 2)
        sub = CalendarSubscription.objects.create(user=self.parent)
        self.client.get(reverse('ical_feed', args=[sub.ics_token]))
        self.assertEqual(unseen_count(self.parent), 2)
        response = self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2026-12'})
        self.assertEqual(response.context['agenda_unread_count'], 1)
        self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2027-01', 'day': '2027-01-19'})
        self.assertEqual(unseen_count(self.parent), 1)
        self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2027-01', 'day': '2027-01-18'})
        self.assertEqual(unseen_count(self.parent), 0)
