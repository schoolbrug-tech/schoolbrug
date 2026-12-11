import re
from datetime import timedelta
from unittest.mock import patch
from django.core import mail
from django.test import TestCase,Client
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser,SchoolYear,LoginEmailChallenge
from accounts.enrollment import enroll
from accounts.forms import SettingsForm
from communication.models import ClassParentChat,ClassChatMembership,MessageRecipient
from communication.class_chats import ensure_annual_chat
from conversations.availability import AvailabilityForm,publish_slots
from conversations.models import ConversationSlot
from students.models import StudentGuardian


class RegistrationPlanningTests(TestCase):
    def setUp(self):
        regression.BoundaryTests.setUp(self)
        self.year=SchoolYear.objects.create(school=self.school,label='Huidig',start_date=timezone.localdate()-timedelta(days=30),end_date=timezone.localdate()+timedelta(days=30))
        self.group.schoolyear=self.year;self.group.save()

    def admin(self):
        user=AppUser.objects.create_user(username='schoolbeheer',school=self.school,role='beheerder',password='TestPassword123!',is_staff=True,is_superuser=True)
        self.client.force_login(user)
        return user

    def availability_data(self):
        day=timezone.localdate()+timedelta(days=14)
        iso=day.isocalendar()
        return {'group':self.group.pk,'weeks':f'{iso.year}-W{iso.week:02d}',
            'weekdays':[str(iso.weekday)],'start':'15:00','end':'16:00','minutes':10,'pause':0}

    def test_week_blocks_preview_then_publish_six_slots(self):
        self.client.force_login(self.teacher)
        before=ConversationSlot.objects.count()
        response=self.client.post(reverse('availability'),self.availability_data())
        self.assertContains(response,'6 tijdvakken')
        self.assertEqual(ConversationSlot.objects.count(),before)
        token=self.client.session['pending_availability']['token']
        self.client.post(reverse('availability'),{'action':'apply','token':token})
        self.assertEqual(ConversationSlot.objects.count(),before+6)

    def test_multiple_weeks_pause_and_duplicate_weeks(self):
        data=self.availability_data();data['weeks']+=', '+data['weeks'];data['pause']=10
        form=AvailabilityForm(data,user=self.teacher)
        self.assertTrue(form.is_valid(),form.errors)
        self.assertEqual(len(form.cleaned_data['rows']),3)

    def test_week_limits_and_other_class_are_rejected(self):
        for field,value in [('weeks','2027-W99'),('weeks','2000-W01'),('group',self.foreign_group.pk),('end','14:00')]:
            data=self.availability_data();data[field]=value
            form=AvailabilityForm(data,user=self.teacher)
            self.assertFalse(form.is_valid())

    def test_publication_is_idempotent_and_conflicts_are_atomic(self):
        day=(timezone.localdate()+timedelta(days=14)).isoformat()
        rows=[{'date':day,'start':'15:00','end':'15:10'}]
        self.assertEqual(publish_slots(self.teacher,self.group,rows),(1,0))
        self.assertEqual(publish_slots(self.teacher,self.group,rows),(0,1))
        with self.assertRaises(ValueError):
            publish_slots(self.teacher,self.group,[{'date':day,'start':'14:00','end':'14:10'},{'date':day,'start':'15:05','end':'15:15'}])
        self.assertFalse(ConversationSlot.objects.filter(datum=day,start_tijd='14:00').exists())

    def test_availability_permission_revoked_after_preview(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse('availability'),self.availability_data())
        token=self.client.session['pending_availability']['token']
        self.teacher.portal_permissions=[];self.teacher.save()
        self.assertEqual(self.client.post(reverse('availability'),{'action':'apply','token':token}).status_code,403)

    def test_yearly_chat_auto_enrolls_parents_and_respects_leaving(self):
        response=self.client.get(reverse('parent_portal'))
        self.assertEqual(response.status_code,200)
        chat=ClassParentChat.objects.get(group=self.group,schoolyear=self.year)
        self.assertTrue(chat.memberships.filter(user=self.parent,active=True).exists())
        self.assertIsNotNone(chat.thread.ontvangers.get(user=self.parent).read_at)
        self.client.post(reverse('leave_parent_chat',args=[chat.pk]))
        self.client.get(reverse('parent_portal'))
        self.assertFalse(chat.memberships.get(user=self.parent).active)
        self.assertEqual(self.client.get(reverse('thread_detail',args=[chat.thread_id])).status_code,404)

    def test_schoolyear_change_creates_separate_chat_and_hides_old_one(self):
        old=ensure_annual_chat(self.group,self.parent)
        self.year.end_date=timezone.localdate()-timedelta(days=1);self.year.save()
        new=SchoolYear.objects.create(school=self.school,label='Nieuw',start_date=timezone.localdate(),end_date=timezone.localdate()+timedelta(days=365))
        self.group.schoolyear=new;self.group.save()
        current=ensure_annual_chat(self.group,self.parent)
        self.assertNotEqual(old.thread_id,current.thread_id)
        old.refresh_from_db();self.assertTrue(old.archived)
        self.assertEqual(self.client.get(reverse('thread_detail',args=[old.thread_id])).status_code,404)

    def test_school_can_add_remove_only_eligible_parents_without_becoming_member(self):
        admin=self.admin()
        self.client.get(reverse('manage_parent_chat',args=[self.group.pk]))
        chat=ClassParentChat.objects.get(group=self.group)
        self.assertFalse(chat.memberships.filter(user=admin).exists())
        self.client.post(reverse('manage_parent_chat',args=[self.group.pk]),{'parent':self.parent.pk,'action':'remove'})
        self.client.force_login(self.parent)
        self.assertEqual(self.client.post(reverse('open_parent_chat',args=[self.group.pk])).status_code,403)
        self.client.force_login(admin)
        self.client.post(reverse('manage_parent_chat',args=[self.group.pk]),{'parent':self.parent.pk,'action':'add'})
        self.client.force_login(self.parent)
        self.assertEqual(self.client.post(reverse('open_parent_chat',args=[self.group.pk])).status_code,302)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('manage_parent_chat',args=[self.group.pk])).status_code,403)

    def test_teacher_cannot_read_parent_chat_even_if_recipient_added(self):
        chat=ensure_annual_chat(self.group,self.parent)
        MessageRecipient.objects.create(thread=chat.thread,user=self.teacher)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('thread_detail',args=[chat.thread_id])).status_code,404)

    def enrollment_data(self):
        return {'email':'nieuw@example.org','first_name':'Nieuwe','last_name':'Ouder',
            'phone':'+31612345678','children':[self.child.pk,self.child2.pk],'checked':'on'}

    def test_school_enrollment_binds_children_and_provides_private_activation(self):
        self.admin()
        response=self.client.post(reverse('enrollment'),self.enrollment_data())
        self.assertContains(response,'Koppeling opgeslagen')
        parent=AppUser.objects.get(email='nieuw@example.org')
        self.assertFalse(parent.has_usable_password())
        self.assertEqual(parent.kinderen.count(),2)
        self.assertEqual(response['Cache-Control'],'private, no-store')
        self.assertEqual(len(mail.outbox),0)
        self.client.post(reverse('enrollment'),self.enrollment_data())
        self.assertEqual(AppUser.objects.filter(email='nieuw@example.org').count(),1)

    def test_enrollment_rejects_teacher_foreign_child_and_employee_email(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('enrollment')).status_code,403)
        self.admin()
        data=self.enrollment_data();data['children']=[self.foreign_child.pk]
        self.client.post(reverse('enrollment'),data)
        self.assertFalse(AppUser.objects.filter(email=data['email']).exists())
        self.teacher.email=data['email'];self.teacher.save()
        self.client.post(reverse('enrollment'),self.enrollment_data())
        self.assertEqual(AppUser.objects.filter(email=data['email']).count(),1)

    def start_code_login(self,client=None,url=None):
        client=client or self.client
        self.school.login_email_code_required=True;self.school.save()
        self.parent.email='ouder@example.org';self.parent.save()
        client.logout()
        response=client.post(url or reverse('login'),{'username':'OUDER@example.org','password':'TestPassword123!'})
        self.assertRedirects(response,reverse('login_code'))
        return re.search(r'\b(\d{6})\b',mail.outbox[-1].body)[1]

    def test_email_login_without_code_when_school_disables_extra_step(self):
        self.parent.email='ouder@example.org';self.parent.save();self.client.logout()
        self.client.post(reverse('login'),{'username':'OUDER@example.org','password':'TestPassword123!'})
        self.assertIn('_auth_user_id',self.client.session)

    def test_code_login_is_two_steps_and_stores_only_digest(self):
        code=self.start_code_login()
        self.assertNotIn('_auth_user_id',self.client.session)
        self.assertNotEqual(LoginEmailChallenge.objects.get().code_digest,code)
        response=self.client.post(reverse('login_code'),{'code':code})
        self.assertEqual(response.status_code,302)
        self.assertEqual(int(self.client.session['_auth_user_id']),self.parent.pk)
        self.assertFalse(LoginEmailChallenge.objects.exists())
        self.assertEqual(self.client.get(reverse('parent_portal')).status_code,200)

    def test_wrong_code_five_times_then_correct_code_is_refused(self):
        code=self.start_code_login();wrong='000000' if code!='000000' else '111111'
        for _ in range(5):self.client.post(reverse('login_code'),{'code':wrong})
        self.client.post(reverse('login_code'),{'code':code})
        self.assertNotIn('_auth_user_id',self.client.session)

    def test_expired_code_and_changed_password_are_refused(self):
        code=self.start_code_login()
        LoginEmailChallenge.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.client.post(reverse('login_code'),{'code':code})
        self.assertNotIn('_auth_user_id',self.client.session)
        code=self.start_code_login()
        self.parent.set_password('AnotherLongPassword123!');self.parent.save()
        self.client.post(reverse('login_code'),{'code':code})
        self.assertNotIn('_auth_user_id',self.client.session)

    def test_other_browser_cannot_use_code_without_password_session(self):
        code=self.start_code_login()
        other=Client();other.post(reverse('login_code'),{'code':code})
        self.assertNotIn('_auth_user_id',other.session)

    def test_old_session_and_admin_login_cannot_bypass_email_code(self):
        self.school.login_email_code_required=True;self.school.save()
        self.assertRedirects(self.client.get(reverse('parent_portal')),reverse('login'))
        code=self.start_code_login(url=reverse('admin:login'))
        self.assertNotIn('_auth_user_id',self.client.session)

    def test_mail_failure_does_not_log_in(self):
        self.school.login_email_code_required=True;self.school.save()
        self.parent.email='ouder@example.org';self.parent.save();self.client.logout()
        with patch('accounts.login_codes.send_mail',side_effect=OSError('offline')):
            response=self.client.post(reverse('login'),{'username':self.parent.username,'password':'TestPassword123!'})
        self.assertContains(response,'kon niet worden verstuurd')
        self.assertNotIn('_auth_user_id',self.client.session)

    def test_code_address_cannot_be_changed_in_settings(self):
        self.school.login_email_code_required=True;self.school.save()
        self.parent.school=self.school
        self.assertTrue(SettingsForm(instance=self.parent).fields['email'].disabled)

    def test_ambiguous_email_does_not_choose_an_account(self):
        self.parent.email='shared@example.org';self.parent.save()
        AppUser.objects.create_user(username='another',school=self.school,role='ouder',email='shared@example.org',password='TestPassword123!')
        self.client.logout()
        self.client.post(reverse('login'),{'username':'shared@example.org','password':'TestPassword123!'})
        self.assertNotIn('_auth_user_id',self.client.session)
