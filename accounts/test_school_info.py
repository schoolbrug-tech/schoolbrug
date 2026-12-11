import io
from tempfile import TemporaryDirectory

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts import test_regressions as regression
from accounts.models import AppUser


class SchoolInformationTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def manager(self):
        admin = AppUser.objects.create_user(username='schoolbeheer', school=self.school, role='beheerder')
        self.client.force_login(admin)

    def test_only_school_manager_can_edit_and_parent_sees_safe_own_school_tabs(self):
        edit = reverse('school_information_edit')
        self.assertEqual(self.client.post(edit, {'naam':'Onbevoegd'}).status_code, 403)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(edit).status_code, 403)
        self.manager()
        response = self.client.post(edit, {'naam':'Mijn school', 'school':self.other.pk,
            'algemene_informatie':'<script>test</script>', 'openingstijden':'Maandag: 08:30–15:00',
            'contact_email':'school@example.org', 'telefoon':'0123456789', 'website':'https://example.org'})
        self.assertEqual(response.status_code, 302)
        self.other.refresh_from_db()
        self.assertEqual(self.other.naam, 'Andere school')
        self.client.force_login(self.parent)
        url = reverse('school_information')
        response = self.client.get(url)
        self.assertContains(response, '&lt;script&gt;test&lt;/script&gt;')
        self.assertNotContains(response, '<script>test</script>')
        self.assertNotContains(response, 'Gegevens bewerken')
        self.assertContains(self.client.get(url, {'tab':'openingstijden'}), 'Maandag: 08:30')
        self.assertContains(self.client.get(url, {'tab':'contact'}), 'school@example.org')
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_logo_is_sanitized_and_only_served_for_authenticated_own_school(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            self.manager()
            raw = io.BytesIO()
            Image.new('RGBA', (1000, 400), (20, 100, 150, 100)).save(raw, 'PNG')
            file = SimpleUploadedFile('logo.png', raw.getvalue(), content_type='image/png')
            response = self.client.post(reverse('school_information_edit'), {'naam':'Logo School','logo':file})
            self.assertEqual(response.status_code, 302)
            self.school.refresh_from_db()
            with self.school.logo.open('rb') as stored, Image.open(stored) as image:
                self.assertEqual(image.size, (512, 205))
                self.assertEqual(image.mode, 'RGBA')
                self.assertNotIn('exif', image.info)
            self.client.force_login(self.parent)
            response = self.client.get(reverse('school_logo'))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Cache-Control'], 'private, no-store')
            self.assertTrue(b''.join(response.streaming_content).startswith(b'\x89PNG'))
            self.assertContains(self.client.get(reverse('home')), 'school-header-logo')
            outsider = AppUser.objects.create_user(username='andere-ouder', school=self.other)
            self.client.force_login(outsider)
            self.assertEqual(self.client.get(reverse('school_logo'), {'school':self.school.pk}).status_code, 404)
            self.client.logout()
            self.assertEqual(self.client.get(reverse('school_logo')).status_code, 302)

    def test_invalid_logo_and_non_web_url_are_rejected(self):
        self.manager()
        file = SimpleUploadedFile('logo.svg', b'<svg xmlns="http://www.w3.org/2000/svg"/>', content_type='image/svg+xml')
        response = self.client.post(reverse('school_information_edit'), {'naam':'Mijn school','logo':file})
        self.assertEqual(response.status_code, 200)
        self.assertIn('logo', response.context['form'].errors)
        response = self.client.post(reverse('school_information_edit'), {'naam':'Mijn school', 'website':'ftp://example.org'})
        self.assertIn('website', response.context['form'].errors)
