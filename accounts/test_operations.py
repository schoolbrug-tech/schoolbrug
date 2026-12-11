from unittest.mock import patch
from django.db import DatabaseError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AuditEvent, LoginRateBucket

class OperationTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def test_login_throttle_blocks_repeated_attempts(self):
        self.client.logout()
        for _ in range(10):
            response=self.client.post(reverse('login'),{'username':'ouder','password':'verkeerd'})
            self.assertEqual(response.status_code,200)
        response=self.client.post(reverse('login'),{'username':'ouder','password':'verkeerd'})
        self.assertEqual(response.status_code,429)
        self.assertEqual(response['Retry-After'],'900')
        self.assertTrue(all('ouder' not in bucket.key for bucket in LoginRateBucket.objects.all()))
        # Untrusted forwarded headers do not evade the rate limit.
        response=self.client.post(reverse('login'),{'username':'ouder','password':'verkeerd'},HTTP_X_FORWARDED_FOR='192.0.2.2')
        self.assertEqual(response.status_code,429)

    def test_health_is_minimal(self):
        self.client.logout()
        response=self.client.get(reverse('health'))
        self.assertEqual(response.json(),{'status':'ok'})

    def test_health_reports_database_failure_without_details(self):
        with patch('config.health.connection.cursor',side_effect=DatabaseError('database password is private')):
            response=self.client.get(reverse('health'))
        self.assertEqual(response.status_code,503)
        self.assertEqual(response.json(),{'status':'unavailable'})

    def test_audit_records_actor_without_message_contents(self):
        self.client.post(reverse('absence_melden',args=[self.child.pk]),{'datum':timezone.localdate().isoformat(),'type':'ziek','reden':'Geheime medische toelichting'})
        event=AuditEvent.objects.get()
        self.assertEqual(event.actor_id,self.parent.pk)
        self.assertEqual(event.school_id,self.school.pk)
        self.assertEqual(event.target_ids,{'student_id':self.child.pk})
        self.assertNotIn('Geheime',str(event.__dict__))

    def test_logout_is_audited(self):
        self.client.post(reverse('logout'))
        self.assertEqual(AuditEvent.objects.get().actor_id,self.parent.pk)

    def test_content_security_policy_blocks_inline_scripts(self):
        response=self.client.get(reverse('home'))
        policy=response['Content-Security-Policy']
        self.assertIn("script-src 'self';",policy)
        self.assertIn("frame-ancestors 'none'",policy)
