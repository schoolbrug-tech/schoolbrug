import io
import json
import zipfile
from datetime import timedelta
from tempfile import TemporaryDirectory
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.test import TestCase,override_settings
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from accounts import test_regressions as regression
from accounts.models import AppUser,ClosureRequest,FeedbackReport,ExternalIdentity
from accounts.external_login import provider_config,verify_token
from communication.models import MessageThread,Message,MessageRecipient,MessageReaction,MediaFile,PushSubscription
from communication.comfort import personal_reminders

OIDC={'google':{'client_id':'fake-client','client_secret':'fake-secret'}}


class ComfortTests(TestCase):
    setUp=regression.BoundaryTests.setUp

    def announcement(self,**changes):
        args={'school':self.school,'groep':self.group,'created_by':self.teacher,'kind':'mededeling','requires_confirmation':True}
        args.update(changes);thread=MessageThread.objects.create(**args)
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        MessageRecipient.objects.create(thread=thread,user=self.teacher)
        return Message.objects.create(thread=thread,sender=self.teacher,body='Bericht')

    def test_bulk_read_keeps_confirmation_and_last_opened_and_foreign_private(self):
        own=self.announcement();secret=self.announcement(school=self.other,groep=self.foreign_group)
        response=self.client.post(reverse('read_all'))
        self.assertEqual(response.status_code,302)
        member=MessageRecipient.objects.get(thread=own.thread,user=self.parent)
        self.assertIsNotNone(member.read_at);self.assertIsNone(member.confirmed_at);self.assertIsNone(member.last_opened_at)
        self.assertIsNone(MessageRecipient.objects.get(thread=secret.thread,user=self.parent).read_at)
        self.assertEqual(self.client.get(reverse('read_all')).status_code,405)

    def test_reaction_toggle_does_not_confirm_or_mark_read(self):
        message=self.announcement()
        self.client.post(reverse('message_thanks',args=[message.pk]));self.assertEqual(MessageReaction.objects.count(),1)
        member=MessageRecipient.objects.get(thread=message.thread,user=self.parent)
        self.assertIsNone(member.confirmed_at);self.assertIsNone(member.read_at)
        self.client.post(reverse('message_thanks',args=[message.pk]));self.assertFalse(MessageReaction.objects.exists())

    def test_reaction_denies_private_foreign_sealed_and_get(self):
        for kwargs in ({'kind':'bericht'},{'school':self.other,'groep':self.foreign_group},{'sealed_at':timezone.now()}):
            message=self.announcement(**kwargs)
            self.assertEqual(self.client.post(reverse('message_thanks',args=[message.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('message_thanks',args=[message.pk])).status_code,405)

    def test_bundle_contains_authorized_files_and_safe_names(self):
        with TemporaryDirectory() as folder,override_settings(MEDIA_ROOT=folder):
            own=self.announcement();secret=self.announcement(school=self.other,groep=self.foreign_group)
            media=MediaFile.objects.create(thread=own.thread,file=ContentFile(b'%PDF-test',name='safe.pdf'),kind='document')
            MediaFile.objects.filter(pk=media.pk).update(original_name='../../..\\evil.pdf')
            MediaFile.objects.create(thread=secret.thread,file=ContentFile(b'SECRET',name='secret.pdf'),kind='document')
            response=self.client.post(reverse('group_bundle',args=[self.group.pk]),{'checked':'on'})
            self.assertEqual(response.status_code,200);self.assertIn('no-store',response['Cache-Control'])
            with zipfile.ZipFile(io.BytesIO(b''.join(response.streaming_content))) as z:
                self.assertEqual(len(z.namelist()),1);self.assertNotIn('/',z.namelist()[0]);self.assertEqual(z.read(z.namelist()[0]),b'%PDF-test')
            with patch('django.core.signals.request_finished.send'):response.close()
            self.assertEqual(self.client.post(reverse('group_bundle',args=[self.foreign_group.pk]),{'checked':'on'}).status_code,404)

    def test_bundle_limits_preview_and_failed_download(self):
        own=self.announcement()
        MediaFile.objects.create(thread=own.thread,file='missing.pdf',byte_size=101*1024*1024)
        url=reverse('group_bundle',args=[self.group.pk])
        self.assertContains(self.client.get(url),'kleinere selectie')
        self.assertEqual(self.client.post(url,{'checked':'on'}).status_code,400)
        MediaFile.objects.update(byte_size=1)
        self.assertEqual(self.client.post(url,{'checked':'on'}).status_code,409)

    @override_settings(WEBPUSH_PRIVATE_KEY='fake',WEBPUSH_SUBJECT='mailto:test@example.org')
    def test_reminders_opt_in_generic_once_and_preferences(self):
        self.announcement()
        PushSubscription.objects.create(user=self.parent,endpoint='https://fcm.googleapis.com/fake',keys={})
        with patch('communication.push.webpush') as send:
            self.assertEqual(personal_reminders(),0);send.assert_not_called()
            self.parent.personal_reminder_minutes=60;self.parent.next_personal_reminder_at=timezone.now()-timedelta(seconds=1);self.parent.save()
            self.assertEqual(personal_reminders(),1);self.assertEqual(personal_reminders(),0)
            self.assertEqual(json.loads(send.call_args.kwargs['data'])['body'],'Er staan nog ongelezen berichten voor je klaar.')
            self.parent.next_personal_reminder_at=timezone.now()-timedelta(seconds=1);self.parent.notification_options={'news':False};self.parent.save()
            send.reset_mock();self.assertEqual(personal_reminders(),0);send.assert_not_called()

    @override_settings(WEBPUSH_PRIVATE_KEY='fake',WEBPUSH_SUBJECT='mailto:test@example.org')
    @patch('communication.push.quiet_now',return_value=True)
    def test_quiet_reminder_keeps_due_time(self,quiet):
        self.parent.personal_reminder_minutes=1440;self.parent.next_personal_reminder_at=timezone.now()-timedelta(seconds=1);self.parent.save()
        due=self.parent.next_personal_reminder_at;self.assertEqual(personal_reminders(),0)
        self.parent.refresh_from_db();self.assertEqual(self.parent.next_personal_reminder_at,due)

    def test_own_photo_strips_metadata_and_does_not_change_child(self):
        with TemporaryDirectory() as folder,override_settings(MEDIA_ROOT=folder):
            raw=io.BytesIO();image=Image.new('RGB',(800,600),'blue');exif=Image.Exif();exif[270]='DO NOT RETAIN';image.save(raw,'JPEG',exif=exif)
            response=self.client.post(reverse('account_photo'),{'photo':SimpleUploadedFile('avatar.jpg',raw.getvalue(),'image/jpeg')})
            self.assertEqual(response.status_code,302);self.parent.refresh_from_db()
            with self.parent.photo.open('rb') as file,Image.open(file) as saved:
                self.assertFalse(saved.getexif());self.assertLessEqual(max(saved.size),512)
            self.child.refresh_from_db();self.assertFalse(self.child.photo)
            self.assertEqual(self.client.get(reverse('edit_student_photo',args=[self.child.pk])).status_code,403)

    def test_pin_locks_private_routes_and_bad_pin_is_throttled(self):
        self.parent.app_pin_hash=make_password('12345');self.parent.save()
        for name,args in [('home',[]),('student_profile',[self.child.pk]),('help',[]),('inbox',[])]:
            self.assertRedirects(self.client.get(reverse(name,args=args)),reverse('app_unlock'),fetch_redirect_response=False)
        for _ in range(10):self.client.post(reverse('app_unlock'),{'pin':'00000'})
        self.assertEqual(self.client.post(reverse('app_unlock'),{'pin':'12345'}).status_code,429)

    def test_pin_unlock_expiry_and_password_recovery(self):
        self.parent.app_pin_hash=make_password('12345');self.parent.app_pin_minutes=1;self.parent.save()
        self.assertEqual(self.client.post(reverse('app_unlock'),{'pin':'12345'}).status_code,302)
        self.assertEqual(self.client.get(reverse('home')).status_code,200)
        session=self.client.session;session['app_unlock']['at']-=120;session.save()
        self.assertRedirects(self.client.get(reverse('home')),reverse('app_unlock'),fetch_redirect_response=False)
        response=self.client.post(reverse('app_pin'),{'password':'TestPassword123!','minutes':5,'disable':'on'})
        self.assertEqual(response.status_code,302);self.parent.refresh_from_db();self.assertFalse(self.parent.app_pin_hash)

    def test_pin_cannot_be_set_without_password(self):
        self.client.post(reverse('app_pin'),{'password':'bad','pin':'12345','repeat':'12345','minutes':5})
        self.parent.refresh_from_db();self.assertFalse(self.parent.app_pin_hash)

    def test_feedback_stays_in_school_and_admin_queue_scoped(self):
        self.client.post(reverse('feedback'),{'body':'Een fictieve suggestie','checked':'on'})
        self.assertEqual(FeedbackReport.objects.get().school,self.school)
        self.assertEqual(self.client.get(reverse('request_queue')).status_code,403)
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)
        FeedbackReport.objects.create(school=self.other,user=self.parent,body='GEHEIM')
        response=self.client.get(reverse('request_queue'));self.assertContains(response,'fictieve suggestie');self.assertNotContains(response,'GEHEIM')

    def test_closure_request_requires_password_then_deactivates_without_child_deletion(self):
        data={'password':'wrong','checked':'on'}
        self.client.post(reverse('account_closure'),data);self.assertFalse(ClosureRequest.objects.exists())
        data['password']='TestPassword123!';self.client.post(reverse('account_closure'),data);item=ClosureRequest.objects.get()
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)
        self.client.post(reverse('request_queue'),{'closure':item.pk,'action':'closed','reviewed':'on','decision':'Bewaarbeoordeling afgerond; terugkoppeling verstuurd.'})
        self.parent.refresh_from_db();self.assertFalse(self.parent.is_active)
        self.assertTrue(type(self.child).objects.filter(pk=self.child.pk).exists())
        self.assertTrue(self.child.verzorgers.filter(guardian=self.parent).exists())

    def test_closure_blocks_self_and_last_admin_and_allows_withdrawal(self):
        item=ClosureRequest.objects.create(school=self.school,user=self.parent)
        self.client.post(reverse('account_closure'),{'withdraw':'1'});item.refresh_from_db();self.assertEqual(item.status,'withdrawn')
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)
        item=ClosureRequest.objects.create(school=self.school,user=self.teacher)
        self.client.post(reverse('request_queue'),{'closure':item.pk,'action':'closed','reviewed':'on','decision':'Fictieve bewaarbeoordeling.'})
        self.teacher.refresh_from_db();self.assertTrue(self.teacher.is_active)

    def test_new_pages_render_and_no_external_login_by_default(self):
        for name in ('help','account_closure','account_photo','app_pin','feedback'):
            self.assertEqual(self.client.get(reverse(name)).status_code,200,name)
        self.client.logout();response=self.client.get(reverse('login'));self.assertNotContains(response,'Aanmelden met Google')
        self.assertEqual(self.client.post(reverse('external_start',args=['google'])).status_code,404)


@override_settings(OIDC_PUBLIC_ORIGIN='https://school.example.org',OIDC_PROVIDERS=OIDC)
class ExternalLoginTests(TestCase):
    setUp=regression.BoundaryTests.setUp
    @classmethod
    def setUpClass(cls):
        super().setUpClass();cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        cls.jwk=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(cls.key.public_key()));cls.jwk.update(kid='test-key',use='sig',alg='RS256')

    def token(self,expected_nonce,**updates):
        now=int(timezone.now().timestamp());claims={'sub':'bound-subject','iss':'https://accounts.google.com','aud':'fake-client','iat':now,'exp':now+300,'nonce':expected_nonce};claims.update(updates)
        return jwt.encode(claims,self.key,algorithm='RS256',headers={'kid':'test-key'})

    def begin(self):
        self.client.logout();response=self.client.post(reverse('external_start',args=['google']))
        self.assertEqual(response.status_code,302);self.assertIn('code_challenge_method=S256',response.url)
        return self.client.session['oidc']

    def test_bound_identity_and_callback_one_use(self):
        ExternalIdentity.objects.create(user=self.parent,provider='google',issuer='https://accounts.google.com',subject='bound-subject')
        state=self.begin()
        with patch('accounts.external_login.bounded_json',side_effect=[{'id_token':self.token(state['nonce'])},{'keys':[self.jwk]}]):
            response=self.client.get(reverse('external_callback',args=['google']),{'state':state['state'],'code':'fake-code'})
        self.assertEqual(response.status_code,302);self.assertEqual(int(self.client.session['_auth_user_id']),self.parent.pk)
        self.client.logout();self.assertEqual(self.client.get(reverse('external_callback',args=['google']),{'state':state['state'],'code':'fake-code'}).status_code,400)

    def test_unbound_subject_never_automatically_creates_account(self):
        before=AppUser.objects.count();state=self.begin()
        with patch('accounts.external_login.bounded_json',side_effect=[{'id_token':self.token(state['nonce'])},{'keys':[self.jwk]}]):
            self.assertEqual(self.client.get(reverse('external_callback',args=['google']),{'state':state['state'],'code':'fake-code'}).status_code,403)
        self.assertEqual(AppUser.objects.count(),before);self.assertNotIn('_auth_user_id',self.client.session)

    def test_wrong_state_and_expiry_do_not_call_provider(self):
        state=self.begin()
        with patch('accounts.external_login.bounded_json') as network:
            self.assertEqual(self.client.get(reverse('external_callback',args=['google']),{'state':'wrong','code':'fake-code'}).status_code,400);network.assert_not_called()
        state=self.begin();session=self.client.session;session['oidc']['at']-=601;session.save()
        self.assertEqual(self.client.get(reverse('external_callback',args=['google']),{'state':state['state'],'code':'fake-code'}).status_code,400)

    def test_rejects_claims_and_signature_manipulation(self):
        config=provider_config('google')
        for updates in ({'aud':'other'},{'iss':'https://evil.invalid'},{'nonce':'wrong'},{'exp':1},{'iat':4102444800},{'azp':'other'}):
            with patch('accounts.external_login.bounded_json',return_value={'keys':[self.jwk]}),self.assertRaises((jwt.PyJWTError,ValueError)):
                verify_token(self.token('nonce',**updates),config,'nonce')
        with self.assertRaises(ValueError):verify_token(jwt.encode({'sub':'x'},'fictional-test-key-of-at-least-32-characters',algorithm='HS256'),config,'nonce')
        other=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        wrong=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(other.public_key()));wrong.update(kid='test-key')
        with patch('accounts.external_login.bounded_json',return_value={'keys':[wrong]}),self.assertRaises(jwt.InvalidSignatureError):
            verify_token(self.token('nonce'),config,'nonce')

    def test_inactive_binding_cannot_sign_in_and_admin_form_is_scoped(self):
        ExternalIdentity.objects.create(user=self.parent,provider='google',issuer='https://accounts.google.com',subject='bound-subject',active=False)
        state=self.begin()
        with patch('accounts.external_login.bounded_json',side_effect=[{'id_token':self.token(state['nonce'])},{'keys':[self.jwk]}]):
            self.assertEqual(self.client.get(reverse('external_callback',args=['google']),{'state':state['state'],'code':'fake-code'}).status_code,403)
        self.client.force_login(self.parent);self.assertEqual(self.client.get(reverse('external_identities')).status_code,403)
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)
        foreign=AppUser.objects.create_user(username='foreign',school=self.other)
        self.client.post(reverse('external_identities'),{'user':foreign.pk,'provider':'google','subject':'foreign','checked':'on'})
        self.assertFalse(ExternalIdentity.objects.filter(subject='foreign').exists())

    def test_school_email_code_still_required(self):
        self.school.login_email_code_required=True;self.school.save();self.parent.email='fake@example.org';self.parent.save()
        ExternalIdentity.objects.create(user=self.parent,provider='google',issuer='https://accounts.google.com',subject='bound-subject')
        state=self.begin()
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'),patch('accounts.external_login.bounded_json',side_effect=[{'id_token':self.token(state['nonce'])},{'keys':[self.jwk]}]):
            response=self.client.get(reverse('external_callback',args=['google']),{'state':state['state'],'code':'fake-code'})
        self.assertRedirects(response,reverse('login_code'),fetch_redirect_response=False);self.assertNotIn('_auth_user_id',self.client.session)

    def test_microsoft_tenant_is_fixed_and_requires_guid(self):
        with override_settings(OIDC_PROVIDERS={'microsoft':{'client_id':'x','client_secret':'y','tenant':'common'}}):self.assertIsNone(provider_config('microsoft'))
        with override_settings(OIDC_PROVIDERS={'microsoft':{'client_id':'x','client_secret':'y','tenant':'00000000-0000-0000-0000-000000000001'}}):
            self.assertEqual(provider_config('microsoft')['issuer'],'https://login.microsoftonline.com/00000000-0000-0000-0000-000000000001/v2.0')
