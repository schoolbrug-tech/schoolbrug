"""Tests: iCal-feed filtering per gebruiker (fase 2)."""
from datetime import datetime
from django.utils import timezone

from django.test import TestCase
from django.urls import reverse

from accounts.models import AppUser, LearningGroup, School
from students.models import Student, StudentGuardian

from .models import AgendaItem, CalendarSubscription


class IcalFeedTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Testschool')
        self.groep6 = LearningGroup.objects.create(school=self.school, naam='Groep 6A')
        self.groep3 = LearningGroup.objects.create(school=self.school, naam='Groep 3A')
        self.ouder = AppUser.objects.create(
            school=self.school, username='ouder1', role='ouder',
            voornaam='E', achternaam='J')
        self.kind = Student.objects.create(school=self.school, groep=self.groep6,
                                           voornaam='K', achternaam='J')
        StudentGuardian.objects.create(student=self.kind, guardian=self.ouder)
        AgendaItem.objects.create(school=self.school, groep=self.groep6,
                                  title='Sportdag groep 6',
                                  start_tijd=timezone.make_aware(datetime(2026, 12, 20, 13, 0)))
        AgendaItem.objects.create(school=self.school, groep=self.groep3,
                                  title='Sinterklaasgroep 3',
                                  start_tijd=timezone.make_aware(datetime(2026, 12, 5, 14, 0)))
        self.sub = CalendarSubscription.objects.create(user=self.ouder)

    def test_feed_bevat_eigen_groep(self):
        resp = self.client.get(reverse('ical_feed', args=[self.sub.ics_token]))
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode()
        self.assertIn('Sportdag groep 6', content)
        self.assertIn('BEGIN:VCALENDAR', content)

    def test_feed_bevat_geen_andere_groep(self):
        """Row-level filtering: ouder ziet alleen items van eigen kind(groep)."""
        resp = self.client.get(reverse('ical_feed', args=[self.sub.ics_token]))
        content = resp.content.decode()
        self.assertNotIn('Sinterklaasgroep 3', content)

    def test_onbekende_token_geen_toegang(self):
        resp = self.client.get(reverse('ical_feed', args=['verkeerd-token']))
        self.assertEqual(resp.status_code, 404)

    def test_month_grid_only_contains_authorized_events(self):
        self.client.force_login(self.ouder)
        response = self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2026-12'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Maandkalender')
        self.assertContains(response, 'Sportdag groep 6')
        self.assertNotContains(response, 'Sinterklaasgroep 3')
        days = [d for week in response.context['weeks'] for d in week if d['in_month']]
        self.assertEqual(len(days), 31)
        self.assertEqual([d['date'].day for d in days if d['events']], [20])

    def test_selected_day_and_all_dates_list(self):
        self.client.force_login(self.ouder)
        url = reverse('agenda_lijst_placeholder')
        default = self.client.get(url)
        self.assertEqual(default.context['view_mode'], 'list')
        self.assertNotContains(default, 'class="calendar-grid"')
        self.assertContains(default, 'Sportdag groep 6')
        empty = self.client.get(url, {'view': 'month', 'month': '2026-12', 'day': '2026-12-19'})
        self.assertEqual(empty.context['items'], [])
        selected = self.client.get(url, {'view': 'month', 'month': '2026-12', 'day': '2026-12-20'})
        self.assertEqual([e.title for e in selected.context['items']], ['Sportdag groep 6'])
        other_month = self.client.get(url, {'view': 'month', 'month': '2027-01'})
        self.assertEqual(other_month.context['items'], [])
        listing = self.client.get(url, {'view': 'list', 'month': '2027-01'})
        self.assertContains(listing, 'Sportdag groep 6')

    def test_calendar_invalid_inputs_and_year_navigation(self):
        self.client.force_login(self.ouder)
        url = reverse('agenda_lijst_placeholder')
        for month in ['no-date', '2026-13', '0001-01', '9999-12']:
            response = self.client.get(url, {'view': 'month', 'month': month, 'day': 'invalid'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['month'], timezone.localdate().replace(day=1))
        response = self.client.get(url, {'view': 'month', 'month': '2026-12', 'day': '2027-01-01'})
        self.assertIsNone(response.context['selected_day'])
        self.assertEqual(response.context['next_month'], '2027-01')
        response = self.client.get(url, {'view': 'month', 'month': '2027-01'})
        self.assertEqual(response.context['previous_month'], '2026-12')

    def test_multi_day_events_use_exclusive_end_and_local_timezone(self):
        from zoneinfo import ZoneInfo
        AgendaItem.objects.create(school=self.school, groep=self.groep6,
            title='Kerstvakantie', all_day=True,
            start_tijd=datetime(2026, 12, 30, tzinfo=ZoneInfo('Europe/Amsterdam')),
            eind_tijd=datetime(2027, 1, 3, tzinfo=ZoneInfo('Europe/Amsterdam')))
        AgendaItem.objects.create(school=self.school, groep=self.groep6,
            title='Laat op de avond',
            start_tijd=datetime(2026, 12, 30, 23, 30, tzinfo=ZoneInfo('UTC')),
            eind_tijd=datetime(2026, 12, 31, 0, 0, tzinfo=ZoneInfo('UTC')))
        self.client.force_login(self.ouder)
        response = self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2027-01'})
        marked = [d['date'].day for w in response.context['weeks'] for d in w if d['events']]
        self.assertEqual(marked, [1, 2])
        response = self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2026-12', 'day': '2026-12-31'})
        self.assertIn('Laat op de avond', [e.title for e in response.context['items']])

    def test_cancelled_and_other_school_events_are_not_in_calendar(self):
        AgendaItem.objects.create(school=self.school, title='Geannuleerd geheim', cancelled=True,
            start_tijd=timezone.make_aware(datetime(2026, 12, 20, 10)))
        other = School.objects.create(naam='Andere school')
        AgendaItem.objects.create(school=other, title='Andere school geheim',
            start_tijd=timezone.make_aware(datetime(2026, 12, 20, 10)))
        self.client.force_login(self.ouder)
        response = self.client.get(reverse('agenda_lijst_placeholder'), {'view': 'month', 'month': '2026-12'})
        self.assertNotContains(response, 'Geannuleerd geheim')
        self.assertNotContains(response, 'Andere school geheim')
