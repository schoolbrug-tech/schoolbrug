import base64
import io
import json
from datetime import datetime, time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock

from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from pywebpush import WebPushException

from accounts import test_regressions as regression
from accounts.models import AppUser, LearningGroup
from students.models import StudentGuardian, Student
from communication.models import MessageThread, Message, MessageRecipient, MediaFile, PushSubscription, PendingPush
from communication.push import enqueue, dispatch, quiet_now, valid_endpoint
from communication.services import vertaal_bericht
from accounts.files import validate_upload
from agenda.models import CalendarSubscription, AgendaItem
from conversations.models import ConversationBooking

class FeatureTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def test_unlinked_parent_loses_previous_child_thread(self):
        thread=MessageThread.objects.create(school=self.school,student=self.child)
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        StudentGuardian.objects.filter(student=self.child,guardian=self.parent).delete()
        self.assertEqual(self.client.get(reverse('thread_detail',args=[thread.pk])).status_code,404)

    def test_unlinked_parent_loses_previous_group_thread(self):
        thread=MessageThread.objects.create(school=self.school,groep=self.group)
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        StudentGuardian.objects.filter(guardian=self.parent).delete()
        self.assertEqual(self.client.get(reverse('thread_detail',args=[thread.pk])).status_code,404)

    def test_parent_page_title_contains_no_markup(self):
        import re
        response=self.client.get(reverse('parent_portal'))
        title=re.search(r'<title>(.*?)</title>',response.content.decode(),re.S).group(1)
        self.assertNotIn('<',title)

    def test_all_project_templates_compile(self):
        from django.template.loader import get_template
        from django.conf import settings
        for file in (settings.BASE_DIR/'templates').rglob('*.html'):
            with self.subTest(template=file.name): get_template(file.relative_to(settings.BASE_DIR/'templates').as_posix())

    def test_thread_renders_and_marks_read(self):
        thread=MessageThread.objects.create(school=self.school,kind='bericht')
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        Message.objects.create(thread=thread,sender=self.teacher,body='Hallo ouder')
        self.assertContains(self.client.get(reverse('thread_detail',args=[thread.pk])),'Hallo ouder')
        self.assertIsNotNone(thread.ontvangers.get(user=self.parent).read_at)

    def test_static_pwa_assets_are_discoverable(self):
        from django.contrib.staticfiles import finders
        for name in ['manifest.json','push.js','icon.svg','service-worker.js']:
            self.assertIsNotNone(finders.find(name))

    def conversation(self):
        thread=MessageThread.objects.create(school=self.school,kind='chat')
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        MessageRecipient.objects.create(thread=thread,user=self.teacher)
        return thread

    def test_staff_can_create_group_chat(self):
        self.client.force_login(self.teacher)
        response=self.client.post(reverse('opstellen'), {'kind':'chat','group':self.group.pk,'title':'Overleg','body':'Hallo allemaal'})
        self.assertEqual(response.status_code,302)
        thread=MessageThread.objects.get()
        self.assertEqual(thread.kind,'chat')
        self.assertTrue(thread.ontvangers.filter(user=self.parent).exists())

    def test_parent_cannot_pause_group_conversation(self):
        thread=self.conversation()
        self.assertEqual(self.client.post(reverse('thread_action',args=[thread.pk]),{'action':'pause'}).status_code,403)

    def test_paused_conversation_rejects_parent_reply(self):
        thread=self.conversation()
        thread.replies_paused=True
        thread.save()
        self.client.post(reverse('thread_detail',args=[thread.pk]),{'body':'Verboden antwoord'})
        self.assertFalse(Message.objects.exists())
        self.client.force_login(self.teacher)
        self.client.post(reverse('thread_detail',args=[thread.pk]),{'body':'Antwoord leerkracht'})
        self.assertEqual(Message.objects.count(),1)

    def test_closed_conversation_rejects_staff_reply(self):
        thread=self.conversation()
        self.client.force_login(self.teacher)
        self.client.post(reverse('thread_action',args=[thread.pk]),{'action':'close'})
        self.client.post(reverse('thread_detail',args=[thread.pk]),{'body':'Te laat'})
        self.assertFalse(Message.objects.exists())

    def test_new_reply_unarchives_for_recipient(self):
        thread=self.conversation()
        MessageRecipient.objects.filter(thread=thread,user=self.parent).update(archived=True)
        self.client.force_login(self.teacher)
        self.client.post(reverse('thread_detail',args=[thread.pk]),{'body':'Nieuw'})
        self.assertFalse(thread.ontvangers.get(user=self.parent).archived)

    def test_muted_recipient_gets_no_push(self):
        thread=self.conversation()
        MessageRecipient.objects.filter(thread=thread,user=self.parent).update(muted=True)
        self.client.force_login(self.teacher)
        self.client.post(reverse('thread_detail',args=[thread.pk]),{'body':'Nieuw'})
        self.assertFalse(PendingPush.objects.exists())

    def test_reply_accepts_multiple_valid_attachments(self):
        thread=self.conversation()
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            response=self.client.post(reverse('thread_detail',args=[thread.pk]), {'body':'Bijlagen', 'file':[
                SimpleUploadedFile('een.pdf',b'%PDF-1.4 test'),SimpleUploadedFile('twee.pdf',b'%PDF-1.4 test')]})
            self.assertEqual(response.status_code,302)
            self.assertEqual(Message.objects.get().attachments.count(),2)
            for media in MediaFile.objects.all(): self.assertEqual(media.kind,'document')

    def test_archive_only_affects_current_user(self):
        thread=self.conversation()
        self.client.post(reverse('thread_action',args=[thread.pk]),{'action':'archive'})
        self.assertTrue(thread.ontvangers.get(user=self.parent).archived)
        self.assertFalse(thread.ontvangers.get(user=self.teacher).archived)

    def test_staff_compose_scopes_recipients(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('opstellen'), {'kind':'mededeling', 'group':self.group.pk,
            'title':'Welkom', 'body':'Schoolnieuws'})
        self.assertEqual(response.status_code, 302)
        thread = MessageThread.objects.get()
        self.assertSetEqual(set(thread.ontvangers.values_list('user_id',flat=True)), {self.teacher.pk, self.parent.pk})
        self.assertEqual(PendingPush.objects.count(), 1)

    def test_teacher_cannot_broadcast_schoolwide(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('opstellen'), {'kind':'mededeling','title':'Nieuws','body':'Tekst'})
        self.assertContains(response, 'Kies één van je groepen')
        self.assertFalse(MessageThread.objects.exists())

    def test_parent_cannot_compose_schoolwide(self):
        self.assertEqual(self.client.get(reverse('opstellen')).status_code, 403)

    def test_staff_cannot_plan_foreign_group(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('planning_create',args=['activiteit']), {'groep':self.foreign_group.pk,
            'titel':'Lek', 'start_tijd':'2027-01-20T13:00'})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<h3>Lek')
        from activities.models import Activity
        self.assertFalse(Activity.objects.filter(titel='Lek').exists())

    def test_staff_planning_saves_own_school(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('planning_create',args=['agenda']), {'groep':self.group.pk,
            'title':'Sportdag', 'start_tijd':'2027-01-20T13:00', 'eind_tijd':'2027-01-20T14:00'})
        self.assertEqual(response.status_code,302)
        self.assertEqual(AgendaItem.objects.get().school_id,self.school.pk)

    def test_invalid_planning_end_time_rejected(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('planning_create',args=['agenda']), {'groep':self.group.pk,
            'title':'Sportdag','start_tijd':'2027-01-20T14:00','eind_tijd':'2027-01-20T13:00'})
        self.assertContains(response,'De eindtijd moet na de begintijd liggen')
        self.assertFalse(AgendaItem.objects.exists())

    def test_slot_string_and_database_constraint(self):
        self.assertIn('15:00-15:10',str(self.slot))
        ConversationBooking.objects.create(slot=self.slot,student=self.child,ouder=self.parent)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ConversationBooking.objects.create(slot=self.slot,student=self.child2,ouder=self.parent)

    def test_cancel_slot_then_another_child_can_book(self):
        booking=ConversationBooking.objects.create(slot=self.slot,student=self.child,ouder=self.parent)
        self.client.post(reverse('gesprek_annuleren',args=[booking.pk]))
        self.client.post(reverse('gesprek_boeken',args=[self.slot.pk,self.child2.pk]))
        self.assertEqual(ConversationBooking.objects.exclude(status='geannuleerd').get().student_id,self.child2.pk)

    def test_calendar_contains_own_booking_and_activity(self):
        ConversationBooking.objects.create(slot=self.slot, student=self.child, ouder=self.parent)
        subscription=CalendarSubscription.objects.create(user=self.parent)
        response=self.client.get(reverse('ical_feed',args=[subscription.ics_token]))
        self.assertContains(response,'Oudergesprek EigenKind')
        self.assertContains(response,'Uitje')
        self.assertNotContains(response,'GEHEIM')

    def test_source_archive_excludes_school_data_and_secrets(self):
        from zipfile import ZipFile
        with TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'accounts').mkdir()
            (root/'accounts'/'models.py').write_text('# code',encoding='utf-8')
            (root/'.env').write_text('SECRET=private',encoding='utf-8')
            (root/'db.sqlite3').write_bytes(b'schooldata')
            (root/'media').mkdir()
            (root/'media'/'kind.pdf').write_bytes(b'private')
            with override_settings(BASE_DIR=root): response=self.client.get(reverse('source_archive'))
            with ZipFile(io.BytesIO(response.content)) as archive:
                self.assertEqual(archive.namelist(),['schoolbrug/accounts/models.py'])

    def test_open_illness_can_be_closed_by_guardian(self):
        from absences.models import Absence
        self.client.post(reverse('absence_melden',args=[self.child.pk]), {'datum':timezone.localdate().isoformat(),'type':'ziek'})
        absence=Absence.objects.get()
        self.assertIsNone(absence.eind_datum)
        self.client.post(reverse('absence_beter',args=[absence.pk]))
        absence.refresh_from_db()
        self.assertEqual(absence.eind_datum,timezone.localdate())

    def test_school_can_disable_parent_absence_reporting(self):
        from absences.models import Absence
        self.school.absenties_melden_ouders=False
        self.school.save()
        self.client.post(reverse('absence_melden',args=[self.child.pk]), {'datum':timezone.localdate().isoformat(),'type':'ziek'})
        self.assertFalse(Absence.objects.exists())

    def test_staff_can_edit_absence(self):
        from absences.models import Absence
        absence=Absence.objects.create(student=self.child,datum=timezone.localdate())
        self.client.force_login(self.teacher)
        response=self.client.post(reverse('absence_staff_edit',args=[absence.pk]), {'student':self.child.pk,
            'datum':timezone.localdate().isoformat(),'type':'anders','reden':'Artsbezoek','status':'bevestigd'})
        self.assertEqual(response.status_code,302)
        absence.refresh_from_db()
        self.assertEqual(absence.reden,'Artsbezoek')
        self.assertEqual(absence.goedgekeurd_door_id,self.teacher.pk)

    def test_reset_calendar_revokes_previous_link(self):
        subscription=CalendarSubscription.objects.create(user=self.parent)
        old=subscription.ics_token
        self.client.post(reverse('reset_feed'))
        subscription.refresh_from_db()
        self.assertNotEqual(old, subscription.ics_token)
        self.assertEqual(self.client.get(reverse('ical_feed',args=[old])).status_code,404)

    def test_ical_escapes_injection_and_folds_utf8(self):
        AgendaItem.objects.create(school=self.school, title='é'*90+'\nBEGIN:VEVENT',start_tijd=timezone.now(),beschrijving='a;b,c')
        subscription=CalendarSubscription.objects.create(user=self.parent)
        content=self.client.get(reverse('ical_feed',args=[subscription.ics_token])).content
        self.assertIn(b'Z\r\n',content)
        self.assertIn(b'\\nBEGIN:VEVENT',content)
        self.assertEqual(content.count(b'\r\nBEGIN:VEVENT'),2)
        self.assertTrue(all(len(line)<=75 for line in content.split(b'\r\n')))
        self.assertIn(b'a\\;b\\,c',content)

    def test_media_download_rejects_nonparticipant(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            thread=MessageThread.objects.create(school=self.school)
            file=MediaFile.objects.create(thread=thread,file=SimpleUploadedFile('info.pdf',b'%PDF-1.4 test'))
            self.assertEqual(self.client.get(reverse('download_media',args=[file.pk])).status_code,404)
            MessageRecipient.objects.create(thread=thread,user=self.parent)
            response=self.client.get(reverse('download_media',args=[file.pk]))
            self.assertEqual(response.status_code,200)
            self.assertEqual(b''.join(response.streaming_content),b'%PDF-1.4 test')
            self.assertEqual(response['Cache-Control'],'private, no-store')

    def test_upload_rejects_executable_disguised_as_photo(self):
        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('foto.jpg',b'<script>evil()</script>'))
        with self.assertRaises(ValidationError):
            validate_upload(SimpleUploadedFile('foto.svg',b'<svg/>'))

    def test_disabled_school_cannot_login(self):
        self.school.actief=False
        self.school.save()
        self.client.logout()
        self.assertFalse(self.client.login(username='ouder',password='TestPassword123!'))

    def test_non_superuser_cannot_enter_global_admin(self):
        self.teacher.is_staff=True
        self.teacher.save()
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get('/admin/').status_code,302)

    def test_import_adds_second_guardian_and_avoids_default_password(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/'input.csv'
            path.write_text('voornaam,achternaam,groep,ouder_email\nNieuw,Kind,A,naam@een.nl\nNieuw,Kind,A,naam@twee.nl\nFout,Kind,A,ongeldig\n',encoding='utf-8')
            call_command('import_leerlingen',csv=str(path),school=self.school.naam,stdout=io.StringIO(),stderr=io.StringIO())
            student=Student.objects.get(voornaam='Nieuw')
            self.assertEqual(student.verzorgers.count(),2)
            for link in student.verzorgers.all(): self.assertFalse(link.guardian.has_usable_password())
            self.assertFalse(Student.objects.filter(voornaam='Fout').exists())

    def test_translation_is_disabled_even_with_a_configured_provider(self):
        thread=MessageThread.objects.create(school=self.school, kind='bericht', created_by=self.teacher)
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        message=Message.objects.create(thread=thread,sender=self.teacher,body='Hallo')
        with patch.dict('os.environ',{'LIBRETRANSLATE_URL':'http://translate:5000'}), patch('urllib.request.urlopen') as urlopen:
            self.assertEqual(vertaal_bericht(message,['en']),{})
            response=self.client.post(reverse('translate_message',args=[message.pk]))
            self.assertEqual(response.status_code,404)
            response=self.client.get(reverse('thread_detail',args=[thread.pk]))
            self.assertNotContains(response,'Vertalen naar')
            self.assertNotContains(response,'Versturen + vertalen')
            response=self.client.post(reverse('thread_detail',args=[thread.pk]), {'body':'Antwoord','vertaal':'1'})
            self.assertEqual(response.status_code,302)
            self.assertTrue(thread.berichten.filter(body='Antwoord').exists())
            urlopen.assert_not_called()

    @override_settings(TRANSLATION_ENABLED=True)
    def test_translation_keeps_original_and_caches(self):
        thread=MessageThread.objects.create(school=self.school)
        message=Message.objects.create(thread=thread,sender=self.teacher,body='Hallo')
        with patch.dict('os.environ',{'LIBRETRANSLATE_URL':'http://translate:5000'}), patch('urllib.request.urlopen') as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value=b'{"translatedText":"Hello"}'
            self.assertEqual(vertaal_bericht(message,['en'])['en'],'Hello')
            vertaal_bericht(message,['en'])
            self.assertEqual(urlopen.call_count,1)
        message.refresh_from_db()
        self.assertEqual(message.body,'Hallo')

    @override_settings(TRANSLATION_ENABLED=True)
    def test_translation_failure_keeps_message(self):
        message=Message.objects.create(thread=MessageThread.objects.create(school=self.school),body='Hallo')
        with patch.dict('os.environ',{'LIBRETRANSLATE_URL':'http://translate:5000'}),patch('urllib.request.urlopen',side_effect=OSError):
            self.assertEqual(vertaal_bericht(message,['en']),{})
        self.assertEqual(message.body,'Hallo')

    def test_settings_validate_and_store_quiet_period(self):
        response=self.client.post(reverse('instellingen'), {'voornaam':'Ouder','achternaam':'Test','taalpref':'en','quiet_start':'22:00','quiet_end':'07:00'})
        self.assertEqual(response.status_code,302)
        self.parent.refresh_from_db()
        self.assertEqual(self.parent.stiltemodus['quiet_start'],'22:00:00')
        self.assertTrue(quiet_now(self.parent,timezone.make_aware(datetime(2026,12,10,23))))
        self.assertFalse(quiet_now(self.parent,timezone.make_aware(datetime(2026,12,10,12))))

class PushTests(TestCase):
    setUp = regression.BoundaryTests.setUp
    def make_delivery(self):
        thread=MessageThread.objects.create(school=self.school)
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        message=Message.objects.create(thread=thread,sender=self.teacher,body='Geheim bericht')
        enqueue(message)
        PushSubscription.objects.create(user=self.parent, endpoint='https://fcm.googleapis.com/fcm/send/test', keys={'p256dh':'test','auth':'test'})
        return PendingPush.objects.get()

    def test_generated_vapid_keys_encrypt_real_webpush_payload(self):
        import os
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives import serialization
        from pywebpush import webpush as real_webpush
        output=io.StringIO()
        call_command('generate_push_keys',stdout=output)
        generated=dict(line.split('=',1) for line in output.getvalue().splitlines())
        browser_key=ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
        encode=lambda value:base64.urlsafe_b64encode(value).rstrip(b'=').decode()
        session=MagicMock()
        session.post.return_value.status_code=201
        result=real_webpush(subscription_info={'endpoint':'https://fcm.googleapis.com/fcm/send/test',
            'keys':{'p256dh':encode(browser_key),'auth':encode(os.urandom(16))}},data='Privé inhoud',
            vapid_private_key=generated['WEBPUSH_PRIVATE_KEY'],vapid_claims={'sub':'mailto:test@example.org'},requests_session=session)
        self.assertEqual(result.status_code,201)
        self.assertTrue(session.post.called)
        self.assertNotIn('Privé inhoud'.encode(),session.post.call_args.kwargs['data'])

    def test_blocks_local_and_untrusted_push_endpoints(self):
        for endpoint in ['http://localhost/push','https://127.0.0.1/x','https://fcm.googleapis.com.evil.example/x','https://user:pass@fcm.googleapis.com/x','https://fcm.googleapis.com:444/x']:
            self.assertFalse(valid_endpoint(endpoint))
        self.assertTrue(valid_endpoint('https://fcm.googleapis.com/fcm/send/token'))

    @override_settings(WEBPUSH_PRIVATE_KEY='test',WEBPUSH_SUBJECT='mailto:test@example.org')
    @patch('communication.push.webpush')
    def test_dispatch_sends_generic_notification(self, webpush):
        delivery=self.make_delivery()
        self.assertEqual(dispatch(),1)
        delivery.refresh_from_db()
        self.assertIsNotNone(delivery.sent_at)
        self.assertNotIn('Geheim',webpush.call_args.kwargs['data'])
        dispatch()
        self.assertEqual(webpush.call_count,1)

    @override_settings(WEBPUSH_PRIVATE_KEY='test',WEBPUSH_SUBJECT='mailto:test@example.org')
    @patch('communication.push.webpush')
    def test_read_message_is_not_pushed(self,webpush):
        delivery=self.make_delivery()
        MessageRecipient.objects.filter(user=self.parent).update(read_at=timezone.now())
        dispatch()
        self.assertFalse(webpush.called)
        delivery.refresh_from_db()
        self.assertIsNotNone(delivery.sent_at)

    @override_settings(WEBPUSH_PRIVATE_KEY='test',WEBPUSH_SUBJECT='mailto:test@example.org')
    @patch('communication.push.quiet_now',return_value=True)
    @patch('communication.push.webpush')
    def test_quiet_mode_defers_notification(self,webpush,quiet):
        delivery=self.make_delivery()
        dispatch()
        self.assertFalse(webpush.called)
        delivery.refresh_from_db()
        self.assertIsNone(delivery.sent_at)
        self.assertEqual(delivery.attempts,0)

    @override_settings(WEBPUSH_PRIVATE_KEY='test',WEBPUSH_SUBJECT='mailto:test@example.org')
    @patch('communication.push.webpush')
    def test_expired_subscription_removed(self,webpush):
        self.make_delivery()
        response=MagicMock(status_code=410)
        webpush.side_effect=WebPushException('Gone',response=response)
        dispatch()
        self.assertFalse(PushSubscription.objects.exists())

    def test_register_rejects_ssrf_and_bad_keys(self):
        response=self.client.post(reverse('push_subscription'),data=json.dumps({'endpoint':'https://127.0.0.1/test','keys':{}}),content_type='application/json')
        self.assertEqual(response.status_code,400)
        self.assertFalse(PushSubscription.objects.exists())

    def test_register_and_unsubscribe(self):
        encode=lambda value:base64.urlsafe_b64encode(value).rstrip(b'=').decode()
        data={'endpoint':'https://fcm.googleapis.com/fcm/send/test','keys':{'p256dh':encode(b'\x04'+b'a'*64),'auth':encode(b'b'*16)}}
        response=self.client.post(reverse('push_subscription'),data=json.dumps(data),content_type='application/json')
        self.assertEqual(response.status_code,200)
        self.client.post(reverse('push_unsubscribe'),data=json.dumps(data),content_type='application/json')
        self.assertFalse(PushSubscription.objects.exists())
