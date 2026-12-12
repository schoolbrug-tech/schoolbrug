import json
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.urls import reverse
from accounts import test_regressions as regression
from communication.models import PushSubscription


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
                   WEBPUSH_PRIVATE_KEY='test-private', WEBPUSH_SUBJECT='mailto:admin@example.org')
class PushSelfTestTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def subscription(self, user=None, suffix='own'):
        return PushSubscription.objects.create(user=user or self.parent,
            endpoint='https://fcm.googleapis.com/' + suffix, keys={'p256dh':'test', 'auth':'test'})

    def send(self, endpoint):
        return self.client.post(reverse('push_test'), json.dumps({'endpoint':endpoint}), content_type='application/json')

    def test_sends_only_current_users_registered_device_and_generic_content(self):
        sub = self.subscription()
        with patch('communication.push_test.webpush') as send:
            self.assertEqual(self.send(sub.endpoint).status_code, 200)
        args = send.call_args.kwargs
        self.assertEqual(args['subscription_info']['endpoint'], sub.endpoint)
        self.assertNotIn(self.child.voornaam, args['data'])
        self.assertIn('testmelding', args['data'])

    def test_cannot_send_to_other_user_unregistered_or_internal_endpoint(self):
        foreign = self.subscription(self.teacher, 'other')
        with patch('communication.push_test.webpush') as send:
            self.assertEqual(self.send(foreign.endpoint).status_code, 404)
            self.assertEqual(self.send('https://fcm.googleapis.com/missing').status_code, 404)
            self.assertEqual(self.send('https://127.0.0.1/').status_code, 400)
            send.assert_not_called()

    def test_test_requires_post_login_and_configured_delivery(self):
        self.assertEqual(self.client.get(reverse('push_test')).status_code, 405)
        sub = self.subscription()
        with override_settings(WEBPUSH_PRIVATE_KEY=''):
            self.assertEqual(self.send(sub.endpoint).status_code, 503)
        self.client.logout()
        self.assertEqual(self.send(sub.endpoint).status_code, 302)

    def test_errors_are_reported_and_selftests_rate_limited(self):
        sub = self.subscription()
        with patch('communication.push_test.webpush', side_effect=OSError):
            self.assertEqual(self.send(sub.endpoint).status_code, 502)
        with patch('communication.push_test.webpush'):
            for _ in range(4):
                self.assertEqual(self.send(sub.endpoint).status_code, 200)
            self.assertEqual(self.send(sub.endpoint).status_code, 429)
