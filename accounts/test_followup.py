from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase,override_settings
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser
from communication.models import MessageThread,Message,MessageRecipient,PendingPush,MessageReminder
from communication.followup import remind
from communication.push import dispatch


class FollowupTests(TestCase):
    setUp=regression.BoundaryTests.setUp

    def announcement(self):
        thread=MessageThread.objects.create(school=self.school,groep=self.group,created_by=self.teacher,
            kind='mededeling',title='Schoolbericht',urgent=True,requires_confirmation=True)
        MessageRecipient.objects.create(thread=thread,user=self.teacher,read_at=timezone.now())
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        Message.objects.create(thread=thread,sender=self.teacher,body='Belangrijke mededeling')
        return thread

    def test_group_displays_pupils_and_guardian_contact_only_to_authorized_teacher(self):
        self.client.force_login(self.teacher)
        response=self.client.get(reverse('group_feed',args=[self.group.pk]))
        self.assertContains(response,'EigenKind')
        self.assertContains(response,'Bericht aan gekoppelde verzorgers')
        self.assertNotContains(response,'GEHEIM')
        self.client.force_login(self.parent)
        self.assertNotContains(self.client.get(reverse('group_feed',args=[self.group.pk])),'Leerlingen en ouders —')

    def test_group_hides_pupil_contacts_when_right_revoked(self):
        self.teacher.portal_permissions=[];self.teacher.save();self.client.force_login(self.teacher)
        self.assertNotContains(self.client.get(reverse('group_feed',args=[self.group.pk])),'EigenKind')
        self.assertEqual(self.client.get(reverse('group_feed',args=[self.foreign_group.pk])).status_code,404)

    def test_guardian_message_shortcut_selects_correct_parent(self):
        self.client.force_login(self.teacher)
        response=self.client.get(reverse('opstellen'),{'kind':'bericht','leerling':self.child.pk,'ontvanger':self.parent.pk})
        form=response.context['form']
        self.assertEqual(str(form['student'].value()),str(self.child.pk))
        self.assertEqual(str(form['recipient'].value()),str(self.parent.pk))

    def test_urgent_composition_and_opening_does_not_confirm(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse('opstellen'),{'title':'Urgent','kind':'mededeling','group':self.group.pk,
            'body':'Schoolbericht','urgent':'on','requires_confirmation':'on'})
        thread=MessageThread.objects.get(title='Urgent')
        self.assertTrue(thread.urgent);self.assertTrue(thread.requires_confirmation)
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(reverse('thread_detail',args=[thread.pk])),'Ik bevestig de ontvangst')
        self.assertIsNone(thread.ontvangers.get(user=self.parent).confirmed_at)
        self.assertContains(self.client.get(reverse('parent_portal')),'Urgente schoolberichten')

    def test_confirmation_is_post_only_idempotent_and_private(self):
        thread=self.announcement();url=reverse('confirm_message',args=[thread.pk])
        self.assertEqual(self.client.get(url).status_code,405)
        self.client.post(url);first=thread.ontvangers.get(user=self.parent).confirmed_at
        self.client.post(url);self.assertEqual(thread.ontvangers.get(user=self.parent).confirmed_at,first)
        self.assertNotContains(self.client.get(reverse('parent_portal')),'Urgente schoolberichten')
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(url).status_code,403)
        outsider=AppUser.objects.create_user(username='other',school=self.other,role='ouder')
        self.client.force_login(outsider);self.assertEqual(self.client.post(url).status_code,404)

    def test_status_is_staff_only_and_rechecks_capability(self):
        thread=self.announcement();url=reverse('receipt_status',args=[thread.pk])
        self.assertEqual(self.client.get(url).status_code,403)
        self.client.force_login(self.teacher);self.assertContains(self.client.get(url),'nog niet bevestigd')
        self.teacher.portal_permissions=[];self.teacher.save()
        self.assertEqual(self.client.get(url).status_code,403)

    def test_reminder_only_targets_unconfirmed_parents_even_after_opening(self):
        thread=self.announcement()
        self.client.get(reverse('thread_detail',args=[thread.pk]))
        opened=thread.ontvangers.get(user=self.parent).last_opened_at
        reminder=remind(self.teacher,thread,'confirmation')
        self.assertEqual(thread.ontvangers.get(user=self.parent).last_opened_at,opened)
        self.assertEqual(reminder.target_count,1)
        self.assertEqual(set(reminder.deliveries.values_list('user_id',flat=True)),{self.parent.pk})
        self.client.post(reverse('confirm_message',args=[thread.pk]))
        MessageReminder.objects.update(created_at=timezone.now()-timedelta(days=2))
        with self.assertRaises(ValueError):remind(self.teacher,thread,'confirmation')

    def test_reminder_daily_limit_and_three_per_parent(self):
        thread=self.announcement();remind(self.teacher,thread,'confirmation')
        with self.assertRaises(ValueError):remind(self.teacher,thread,'confirmation')
        for _ in range(2):
            MessageReminder.objects.update(created_at=timezone.now()-timedelta(days=2))
            thread.ontvangers.update(last_reminded_at=timezone.now()-timedelta(days=2))
            remind(self.teacher,thread,'confirmation')
        MessageReminder.objects.update(created_at=timezone.now()-timedelta(days=2))
        thread.ontvangers.update(last_reminded_at=timezone.now()-timedelta(days=2))
        with self.assertRaises(ValueError):remind(self.teacher,thread,'confirmation')
        self.assertEqual(thread.ontvangers.get(user=self.parent).reminder_count,3)

    @override_settings(WEBPUSH_PRIVATE_KEY='test',WEBPUSH_SUBJECT='mailto:test@example.org')
    def test_queued_reminder_skipped_after_confirmation(self):
        thread=self.announcement();reminder=remind(self.teacher,thread,'confirmation')
        self.client.post(reverse('confirm_message',args=[thread.pk]))
        with patch('communication.push.webpush') as send:dispatch()
        send.assert_not_called();self.assertIsNotNone(reminder.deliveries.get().sent_at)

    def test_muted_parent_gets_in_app_followup_without_push(self):
        thread=self.announcement();thread.ontvangers.filter(user=self.parent).update(muted=True,read_at=timezone.now(),archived=True)
        reminder=remind(self.teacher,thread,'confirmation')
        self.assertEqual(reminder.target_count,1);self.assertFalse(reminder.deliveries.exists())
        member=thread.ontvangers.get(user=self.parent)
        self.assertIsNone(member.read_at);self.assertFalse(member.archived)

    def test_no_reminder_for_closed_or_unlinked_parent(self):
        thread=self.announcement();thread.closed=True;thread.save()
        with self.assertRaises(ValueError):remind(self.teacher,thread,'confirmation')
        thread.closed=False;thread.save();self.parent.kinderen.all().delete()
        with self.assertRaises(ValueError):remind(self.teacher,thread,'confirmation')

    def test_chat_cannot_be_marked_urgent(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse('opstellen'),{'title':'Chat','kind':'chat','group':self.group.pk,'body':'Hallo','urgent':'on'})
        self.assertFalse(MessageThread.objects.filter(title='Chat').exists())
