import io
from datetime import timedelta
from tempfile import TemporaryDirectory

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase, RequestFactory, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts import test_regressions as regression
from accounts.middleware import client_address
from accounts.models import AppUser, LearningGroup
from communication.models import MessageThread, MediaFile, MessageRecipient
from communication.questionnaires import publish
from communication.followup import eligible_members
from conversations.models import ConversationBooking, ConversationSlot


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class NecessaryImprovementTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def admin(self, school=None):
        user = AppUser.objects.create_user(username='beheer'+str(school.pk if school else self.school.pk),
            school=school or self.school, role='beheerder', email='admin@example.org')
        self.client.force_login(user)
        return user

    def test_expired_slot_cannot_be_booked_and_is_not_listed(self):
        self.slot.datum = timezone.localdate()-timedelta(days=1)
        self.slot.save()
        response = self.client.post(reverse('gesprek_boeken', args=[self.slot.pk, self.child.pk]), follow=True)
        self.assertContains(response, 'al begonnen of afgelopen')
        self.assertFalse(ConversationBooking.objects.exists())
        self.assertEqual(list(response.context['slotjes']), [])

    def test_current_day_started_slot_is_blocked(self):
        self.slot.datum = timezone.localdate()
        self.slot.save()
        now = timezone.localtime().replace(hour=16, minute=0)
        with override_settings(TIME_ZONE='Europe/Amsterdam'):
            from unittest.mock import patch
            with patch('conversations.views.timezone.localtime', return_value=now):
                self.client.post(reverse('gesprek_boeken', args=[self.slot.pk, self.child.pk]))
        self.assertFalse(ConversationBooking.objects.exists())

    def test_slot_occupancy_queries_do_not_grow_per_slot_and_weeks_are_filtered(self):
        self.slot.datum = timezone.localdate()+timedelta(days=1)
        self.slot.save()
        other_week = self.slot.datum+timedelta(days=14)
        ConversationSlot.objects.create(groep=self.group, mentor=self.teacher, datum=other_week,
                                       start_tijd=self.slot.start_tijd, eind_tijd=self.slot.eind_tijd)
        response = self.client.get(reverse('tijdvakken'))
        self.assertEqual(len(response.context['weeks']), 2)
        with self.assertNumQueries(1):
            slots = list(response.context['slotjes'].all())
            for slot in slots:
                _ = slot.occupied
                _ = slot.mentor.get_full_name()
        self.assertEqual(len(slots), 1)

    def test_schoolwide_announcement_reaches_staff_but_not_other_schools(self):
        self.admin()
        self.client.post(reverse('opstellen'), {'kind':'mededeling', 'title':'Schoolbreed', 'body':'Nieuws'})
        thread = MessageThread.objects.get(title='Schoolbreed')
        self.assertTrue(thread.ontvangers.filter(user=self.teacher).exists())
        self.assertFalse(thread.ontvangers.exclude(user__school=self.school).exists())
        self.client.force_login(self.teacher)
        self.assertContains(self.client.get(reverse('thread_detail', args=[thread.pk])), 'Schoolbreed')

    def test_publication_confirms_count_and_form_uses_checkboxes(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('opstellen'), {'kind':'mededeling', 'group':self.group.pk,
            'title':'Nieuws', 'body':'Bericht'}, follow=True)
        self.assertContains(response, 'Bericht geplaatst voor 1 ontvangers')
        response = self.client.get(reverse('opstellen'))
        self.assertNotContains(response, 'Ctrl of Command')
        self.assertContains(response, 'Bericht publiceren')
        self.assertContains(response, 'name="recipients"')
        self.assertNotContains(response, 'select multiple')

    def test_admin_can_view_same_school_poll_without_access_to_private_messages(self):
        form = publish(self.teacher, {'kind':'poll','title':'Keuze','description':'Kies','group':self.group,
            'closes_at':timezone.now()+timedelta(days=1)}, [{'prompt':'Ja of nee?','kind':'yesno','required':True,'options':[]}])
        admin = self.admin()
        self.assertContains(self.client.get(reverse('questionnaire_list')), 'Keuze')
        self.assertEqual(self.client.get(reverse('questionnaire_results', args=[form.pk])).status_code, 200)
        export = self.client.get(reverse('questionnaire_export', args=[form.pk]))
        self.assertEqual(export.status_code, 200)
        self.assertIn('keuze-', export['Content-Disposition'])
        private = MessageThread.objects.create(school=self.school, kind='bericht', created_by=self.teacher, title='Privé')
        MessageRecipient.objects.create(thread=private, user=self.teacher)
        self.assertEqual(self.client.get(reverse('thread_detail', args=[private.pk])).status_code, 404)
        self.assertFalse(form.thread.ontvangers.filter(user=admin).exists())
        self.admin(self.other)
        self.assertEqual(self.client.get(reverse('questionnaire_results', args=[form.pk])).status_code, 404)

    def test_recipient_checks_are_bounded_and_revoked_links_are_excluded(self):
        thread = MessageThread.objects.create(school=self.school, groep=self.group, kind='mededeling')
        MessageRecipient.objects.create(thread=thread, user=self.parent)
        with self.assertNumQueries(1):
            self.assertEqual([m.user_id for m in eligible_members(thread)], [self.parent.pk])
        self.parent.kinderen.all().delete()
        self.assertEqual(eligible_members(thread), [])

    def test_translation_preference_is_hidden_when_translation_disabled(self):
        response = self.client.get(reverse('instellingen'))
        self.assertNotContains(response, 'Taal voor vertalingen')

    def test_forwarded_address_follows_explicit_proxy_policy(self):
        request = RequestFactory().get('/', REMOTE_ADDR='192.0.2.1', HTTP_X_FORWARDED_FOR='192.0.2.2, 203.0.113.9')
        with override_settings(SECURE_PROXY_SSL_HEADER=None):
            self.assertEqual(client_address(request), '192.0.2.1')
        with override_settings(SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https')):
            self.assertEqual(client_address(request), '203.0.113.9')

    def photo(self, name='kind.png'):
        data = io.BytesIO()
        Image.new('RGB', (8, 8), 'red').save(data, 'PNG')
        return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')

    def test_attachment_keeps_recognizable_name_and_actual_transformed_type(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            thread = MessageThread.objects.create(school=self.school, kind='bericht')
            MessageRecipient.objects.create(thread=thread, user=self.parent)
            media = MediaFile.objects.create(thread=thread, file=self.photo('school-uitje.png'))
            self.assertEqual(media.original_name, 'school-uitje.jpg')
            self.assertEqual(media.mime_type, 'image/jpeg')
            self.assertGreater(media.byte_size, 0)
            response = self.client.get(reverse('download_media', args=[media.pk]))
            self.assertIn('school-uitje.jpg', response['Content-Disposition'])
            b''.join(response.streaming_content)

    def test_old_profile_photo_removed_after_commit_but_preserved_on_rollback(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            self.child.photo = self.photo()
            self.child.save()
            old_name, storage = self.child.photo.name, self.child.photo.storage
            with self.captureOnCommitCallbacks(execute=True):
                self.child.photo = self.photo('nieuw.png')
                self.child.save(update_fields=['photo', 'updated_at'])
                self.assertTrue(storage.exists(old_name))
            self.assertFalse(storage.exists(old_name))
            current = self.child.photo.name
            with self.captureOnCommitCallbacks(execute=True):
                try:
                    with transaction.atomic():
                        self.child.photo = ''
                        self.child.save(update_fields=['photo'])
                        raise ValueError('rollback')
                except ValueError:
                    pass
            self.assertTrue(storage.exists(current))
