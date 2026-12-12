import io
import re
from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command, CommandError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import AppUser, InstallationSetup, LearningGroup, School, UserRoleAssignment
from accounts.onboarding import key_digest


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class FirstInstallationTests(TestCase):
    def prepare(self):
        output = io.StringIO()
        call_command('begin_setup', stdout=output)
        return output.getvalue().strip().splitlines()[-1]

    def data(self, token):
        return {'setup_key': token, 'school': 'Voorbeeldschool', 'first_name': 'School', 'last_name': 'Beheer',
                'email': 'beheer@example.org', 'password': 'VoldoendeLang!729', 'password_repeat': 'VoldoendeLang!729'}

    def test_setup_locked_without_server_authorization(self):
        self.assertContains(self.client.get(reverse('first_setup')), 'begin_setup', status_code=403)
        self.assertFalse(AppUser.objects.exists())

    def test_login_setup_link_requires_live_server_authorization_and_empty_installation(self):
        login = reverse('login')
        label = 'Nieuwe schoolinstallatie inrichten'
        self.assertNotContains(self.client.get(login), label)
        self.prepare()
        self.assertContains(self.client.get(login), label)
        InstallationSetup.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertNotContains(self.client.get(login), label)
        self.prepare()
        School.objects.create(naam='Ingericht')
        self.assertNotContains(self.client.get(login), label)

    def test_login_setup_link_hidden_after_first_admin_created(self):
        token = self.prepare()
        self.client.post(reverse('first_setup'), self.data(token))
        self.assertNotContains(self.client.get(reverse('login')), 'Nieuwe schoolinstallatie inrichten')

    def test_key_is_hashed_rotates_and_expires(self):
        first = self.prepare()
        self.assertEqual(InstallationSetup.objects.get().token_digest, key_digest(first))
        second = self.prepare()
        self.assertNotEqual(first, second)
        self.client.post(reverse('first_setup'), self.data(first))
        self.assertFalse(AppUser.objects.exists())
        InstallationSetup.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.client.post(reverse('first_setup'), self.data(second)).status_code, 403)

    def test_create_admin_email_login_and_no_reclaim(self):
        token = self.prepare()
        self.assertRedirects(self.client.post(reverse('first_setup'), self.data(token)),
                             reverse('login') + '?next=' + reverse('setup_dashboard'))
        admin = AppUser.objects.get()
        self.assertEqual(admin.email, 'beheer@example.org')
        self.assertTrue(admin.is_superuser)
        self.assertEqual(InstallationSetup.objects.get().token_digest, '')
        self.client.post(reverse('first_setup'), self.data(token))
        self.assertEqual(AppUser.objects.count(), 1)
        with self.assertRaises(CommandError):
            call_command('begin_setup', stdout=io.StringIO())
        response = self.client.post(reverse('login'), {'username': admin.email, 'password': 'VoldoendeLang!729'})
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(reverse('setup_dashboard')), 'School inrichten')

    def test_existing_school_cannot_be_claimed(self):
        self.prepare()
        School.objects.create(naam='Bestaand')
        response = self.client.post(reverse('first_setup'), self.data('any'))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(AppUser.objects.exists())

    def test_weak_password_and_wrong_key_rejected(self):
        token = self.prepare()
        data = self.data(token)
        data.update(password='123', password_repeat='123')
        self.client.post(reverse('first_setup'), data)
        self.assertFalse(AppUser.objects.exists())
        self.assertContains(self.client.post(reverse('first_setup'), self.data('wrong')), 'ongeldig')

    def test_setup_rate_limited(self):
        self.prepare()
        for _ in range(10):
            self.client.post(reverse('first_setup'), self.data('wrong'))
        self.assertEqual(self.client.post(reverse('first_setup'), self.data('wrong')).status_code, 429)

    def test_csrf_required_for_first_claim(self):
        token = self.prepare()
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse('first_setup'), self.data(token)).status_code, 403)
        self.assertFalse(AppUser.objects.exists())


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SchoolAdministrationTests(TestCase):
    def setUp(self):
        self.school = School.objects.create(naam='Voorbeeld')
        self.other = School.objects.create(naam='Andere')
        self.admin = AppUser.objects.create_user(username='admin', school=self.school, role='beheerder',
                                                email='admin@example.org', password='Veilig123!')
        self.teacher = AppUser.objects.create_user(username='teacher', school=self.school, role='leerkracht', email='teacher@example.org')
        self.group = LearningGroup.objects.create(school=self.school, naam='Groep 4')
        self.foreign_group = LearningGroup.objects.create(school=self.other, naam='Andere groep')
        self.client.force_login(self.admin)

    def staff_data(self):
        return {'email': 'nieuw@example.org', 'first_name': 'Nieuwe', 'last_name': 'Leerkracht', 'role': 'leerkracht',
                'groups': [self.group.pk], 'permissions': ['view_pupils', 'communicate_personal'], 'active': 'on'}

    def test_school_admin_creates_staff_with_scoped_rights_and_no_password(self):
        response = self.client.post(reverse('setup_staff'), self.staff_data())
        self.assertRedirects(response, reverse('setup_staff'))
        member = AppUser.objects.get(email='nieuw@example.org')
        self.assertFalse(member.has_usable_password())
        self.assertFalse(member.is_staff)
        self.assertFalse(member.is_superuser)
        self.assertEqual(member.school, self.school)
        self.assertEqual(member.portal_permissions, ['view_pupils', 'communicate_personal'])
        self.assertEqual(member.rollen.get().group, self.group)

    def test_staff_cannot_be_promoted_or_assigned_to_other_school(self):
        for field, value in [('groups', [self.foreign_group.pk]), ('role', 'beheerder'), ('permissions', ['invented'])]:
            data = self.staff_data()
            data[field] = value
            self.client.post(reverse('setup_staff'), data)
        self.assertFalse(AppUser.objects.filter(email='nieuw@example.org').exists())

    def test_non_admin_cannot_use_any_setup_write_route(self):
        self.client.force_login(self.teacher)
        for name in ('setup_dashboard', 'setup_staff', 'setup_groups', 'setup_invitations', 'setup_security'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.assertEqual(self.client.post(reverse('setup_invite', args=[self.admin.pk])).status_code, 403)

    def test_cannot_edit_or_invite_foreign_user_or_admin(self):
        foreign = AppUser.objects.create_user(username='foreign', school=self.other, role='leerkracht')
        for person in (foreign, self.admin):
            self.assertEqual(self.client.post(reverse('setup_staff_edit', args=[person.pk]), self.staff_data()).status_code, 404)
        self.assertEqual(self.client.post(reverse('setup_invite', args=[foreign.pk])).status_code, 404)

    def test_edit_assignments_revoke_old_group_and_functions(self):
        UserRoleAssignment.objects.create(user=self.teacher, role='leerkracht', group=self.group)
        data = self.staff_data()
        data.update(email=self.teacher.email, groups=[], permissions=[], active='')
        self.client.post(reverse('setup_staff_edit', args=[self.teacher.pk]), data)
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.is_active)
        self.assertFalse(self.teacher.rollen.exists())
        self.assertEqual(self.teacher.portal_permissions, [])

    def test_group_creation_scoped_to_own_school_and_idempotent(self):
        for _ in range(2):
            self.client.post(reverse('setup_groups'), {'name': 'Groep 5', 'school': self.other.pk})
        self.assertEqual(LearningGroup.objects.filter(school=self.school, naam='Groep 5').count(), 1)
        self.assertFalse(LearningGroup.objects.filter(school=self.other, naam='Groep 5').exists())

    def test_year_creation_and_group_linking_preserve_school_boundaries(self):
        from accounts.models import SchoolYear
        data = {'action':'year', 'label':'2026-2027', 'start_date':'2026-08-01', 'end_date':'2027-07-31'}
        self.client.post(reverse('setup_groups'), data)
        year = SchoolYear.objects.get(school=self.school)
        self.client.post(reverse('setup_groups'), {'name':self.group.naam, 'schoolyear':year.pk})
        self.group.refresh_from_db()
        self.assertEqual(self.group.schoolyear, year)
        foreign = SchoolYear.objects.create(school=self.other, label='Ander', start_date='2026-08-01', end_date='2027-07-31')
        self.client.post(reverse('setup_groups'), {'name':self.group.naam, 'schoolyear':foreign.pk})
        self.group.refresh_from_db()
        self.assertEqual(self.group.schoolyear, year)
        data['label'] = 'Overlap'
        self.assertContains(self.client.post(reverse('setup_groups'), data), 'overlapt')
        self.assertEqual(SchoolYear.objects.filter(school=self.school).count(), 1)

    def test_invitation_activates_password_and_allows_email_login(self):
        self.teacher.set_unusable_password()
        self.teacher.save()
        url = reverse('setup_invite', args=[self.teacher.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r'https?://[^\s]+', mail.outbox[0].body).group()
        self.client.logout()
        response = self.client.get(link)
        self.assertEqual(response.status_code, 302)
        path = response.url
        self.client.post(path, {'new_password1': 'EenNieuw!Wachtwoord729', 'new_password2': 'EenNieuw!Wachtwoord729'})
        self.teacher.refresh_from_db()
        self.assertTrue(self.teacher.check_password('EenNieuw!Wachtwoord729'))
        self.assertEqual(self.client.get(link).status_code, 200)
        self.assertTrue(self.client.login(username=self.teacher.email, password='EenNieuw!Wachtwoord729'))

    def test_smtp_failure_does_not_claim_invitation_sent(self):
        self.teacher.set_unusable_password()
        self.teacher.save()
        with patch('accounts.onboarding.send_mail', side_effect=OSError):
            response = self.client.post(reverse('setup_invite', args=[self.teacher.pk]), follow=True)
        self.assertContains(response, 'Uitnodiging niet verstuurd')

    def test_security_requires_delivered_code_before_enabling(self):
        url = reverse('setup_security')
        self.client.post(url, {'action': 'send'})
        self.school.refresh_from_db()
        self.assertFalse(self.school.login_email_code_required)
        self.client.post(url, {'action': 'verify', 'code': 'bad'})
        code = re.search(r'\b\d{6}\b', mail.outbox[-1].body).group()
        response = self.client.post(url, {'action': 'verify', 'code': code}, follow=True)
        self.assertContains(response, 'Extra e-mailcode ingeschakeld')
        self.school.refresh_from_db()
        self.assertTrue(self.school.login_email_code_required)
        self.assertEqual(self.client.get(reverse('setup_dashboard')).status_code, 200)
        self.client.logout()
        response = self.client.post(reverse('login'), {'username': self.admin.email, 'password': 'Veilig123!'})
        self.assertRedirects(response, reverse('login_code'))

    def test_security_blocks_missing_addresses_expired_codes_and_delivery_failure(self):
        url = reverse('setup_security')
        self.teacher.email = ''
        self.teacher.save()
        self.assertContains(self.client.post(url, {'action': 'send'}), 'e-mailadres')
        self.assertEqual(len(mail.outbox), 0)
        self.teacher.email = 'teacher@example.org'
        self.teacher.save()
        with patch('accounts.onboarding.send_mail', side_effect=OSError):
            self.assertContains(self.client.post(url, {'action': 'send'}), 'niet worden verstuurd')
        self.client.post(url, {'action': 'send'})
        session = self.client.session
        pending = session['setup_security']
        pending['expires'] = 0
        session['setup_security'] = pending
        session.save()
        code = re.search(r'\b\d{6}\b', mail.outbox[-1].body).group()
        self.client.post(url, {'action': 'verify', 'code': code})
        self.school.refresh_from_db()
        self.assertFalse(self.school.login_email_code_required)
