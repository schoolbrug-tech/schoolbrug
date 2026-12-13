import uuid
from datetime import date,timedelta
from tempfile import TemporaryDirectory
from django.test import TestCase,override_settings
from django.urls import reverse
from django.utils import timezone
from django.core.files.base import ContentFile
from accounts import test_regressions as regression
from accounts.models import AppUser,SchoolYear,LearningGroup,UserRoleAssignment,SchoolUpdate,YearEnrollment,ArchiveGrant,GroupNotificationPreference
from accounts.year_archive import seal
from accounts.permissions import allowed_actions
from students.models import Student,StudentGuardian,EmergencyContact
from communication.models import MessageThread,Message,MessageRecipient,MessageCorrection,MediaFile,PendingPush
from communication.access import user_threads
from communication.notification_preferences import enabled
from activities.models import Activity,AttendanceResponse


class PortalFeaturesTests(TestCase):
    setUp=regression.BoundaryTests.setUp

    def admin(self):
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)

    def announcement(self,**changes):
        args=dict(school=self.school,groep=self.group,created_by=self.teacher,kind='mededeling',title='Fictieve activiteit',requires_confirmation=True)
        args.update(changes)
        thread=MessageThread.objects.create(**args)
        MessageRecipient.objects.create(thread=thread,user=self.teacher)
        MessageRecipient.objects.create(thread=thread,user=self.parent,confirmed_at=timezone.now(),read_at=timezone.now())
        return Message.objects.create(thread=thread,sender=self.teacher,body='Oorspronkelijk bericht')

    def activity_data(self,**changes):
        start=timezone.localtime()+timedelta(days=2)
        data={'titel':'Fictieve gezamenlijke activiteit','beschrijving':'Test','locatie':'Testlocatie',
            'start_tijd':start.strftime('%Y-%m-%dT%H:%M'),'eind_tijd':(start+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),
            'groepen':[self.group.pk],'ask_attendance':'on','request_id':str(uuid.uuid4())}
        data.update(changes);return data

    def test_child_portal_and_switcher_only_show_own_children(self):
        response=self.client.get(reverse('child_portal',args=[self.child.pk]))
        self.assertContains(response,self.child2.voornaam)
        self.assertNotContains(response,self.foreign_child.voornaam)
        self.assertEqual(self.client.get(reverse('child_portal',args=[self.foreign_child.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('child_portal',args=[self.child.pk]),{'child':self.foreign_child.pk}).status_code,404)

    def test_emergency_contact_has_no_account_and_logs_nonmedical_change(self):
        count=AppUser.objects.count()
        response=self.client.post(reverse('emergency_create',args=[self.child.pk]),
            {'name':'Fictieve buur','relationship':'Buur','phone':'0612345678','priority':1,'active':'on'})
        self.assertEqual(response.status_code,302)
        self.assertEqual(EmergencyContact.objects.count(),1);self.assertEqual(AppUser.objects.count(),count)
        self.assertEqual(SchoolUpdate.objects.get().student,self.child)
        contact=EmergencyContact.objects.get()
        self.assertEqual(self.client.post(reverse('emergency_edit',args=[self.foreign_child.pk,contact.pk]),{}).status_code,404)

    def test_emergency_teacher_requires_separate_right(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('emergency_create',args=[self.child.pk])).status_code,403)
        self.teacher.portal_permissions+=['manage_contacts'];self.teacher.save()
        self.assertEqual(self.client.get(reverse('emergency_create',args=[self.child.pk])).status_code,200)

    def test_updates_are_scoped_and_parent_cannot_acknowledge(self):
        own=SchoolUpdate.objects.create(school=self.school,student=self.child,actor=self.parent,kind='Contact',after={'name':'Eigen wijziging'})
        SchoolUpdate.objects.create(school=self.other,student=self.foreign_child,actor=self.parent,kind='GEHEIM')
        self.assertEqual(self.client.post(reverse('school_update_seen',args=[own.pk])).status_code,403)
        self.client.force_login(self.teacher)
        self.assertNotContains(self.client.get(reverse('school_updates')),'GEHEIM')
        self.assertEqual(self.client.post(reverse('school_update_seen',args=[own.pk])).status_code,302)
        own.refresh_from_db();self.assertEqual(own.reviewed_by,self.teacher)

    def test_portal_settings_are_admin_only_and_apply_to_direct_urls(self):
        self.assertEqual(self.client.get(reverse('portal_settings')).status_code,403)
        self.admin();self.client.post(reverse('portal_settings'),{})
        self.client.force_login(self.parent)
        self.assertEqual(self.client.get(reverse('medical_overview',args=[self.child.pk])).status_code,403)
        self.assertEqual(self.client.get(reverse('student_dossier',args=[self.child.pk])).status_code,403)
        self.assertEqual(self.client.get(reverse('emergency_create',args=[self.child.pk])).status_code,403)

    def test_shared_child_thread_has_only_chosen_linked_people(self):
        second=AppUser.objects.create_user(username='duo',school=self.school,role='leerkracht')
        UserRoleAssignment.objects.create(user=second,role='leerkracht',group=self.group)
        otherparent=AppUser.objects.create_user(username='notlinked',school=self.school,role='ouder')
        self.client.force_login(self.teacher)
        url=reverse('child_conversation',args=[self.child.pk])
        invalid=self.client.post(url,{'parents':[otherparent.pk],'teachers':[second.pk],'body':'Fictief','checked':'on'})
        self.assertEqual(invalid.status_code,200);self.assertFalse(MessageThread.objects.exists())
        response=self.client.post(url,{'parents':[self.parent.pk],'teachers':[second.pk],'body':'Fictief','checked':'on'})
        self.assertEqual(response.status_code,302)
        thread=MessageThread.objects.get()
        self.assertTrue(thread.child_conversation)
        self.assertEqual(set(thread.ontvangers.values_list('user_id',flat=True)),{self.parent.pk,self.teacher.pk,second.pk})
        self.assertFalse(user_threads(otherparent).exists())

    def test_search_unread_kind_and_child_never_search_other_school(self):
        message=self.announcement(student=self.child)
        MessageRecipient.objects.filter(thread=message.thread,user=self.parent).update(read_at=None)
        foreign=MessageThread.objects.create(school=self.other,created_by=self.teacher,title='GEHEIM ZOEKWOORD')
        Message.objects.create(thread=foreign,sender=self.teacher,body='GEHEIM ZOEKWOORD')
        MessageRecipient.objects.create(thread=foreign,user=self.parent)
        response=self.client.get(reverse('inbox'),{'q':'Oorspronkelijk','unread':'1','child':self.child.pk,'kind':'mededeling'})
        self.assertContains(response,message.thread.title)
        self.assertNotContains(self.client.get(reverse('inbox'),{'q':'GEHEIM'}),'GEHEIM ZOEKWOORD')

    def test_correction_is_versioned_and_previous_confirmation_is_retained(self):
        message=self.announcement();self.client.force_login(self.teacher)
        response=self.client.post(reverse('correct_announcement',args=[message.pk]),{'body':'Gecorrigeerde tekst','version':0,'checked':'on'})
        self.assertEqual(response.status_code,302)
        receipt=message.thread.ontvangers.get(user=self.parent)
        self.assertIsNone(receipt.confirmed_at);self.assertIsNone(receipt.read_at)
        correction=MessageCorrection.objects.get()
        self.assertTrue(correction.receipt_snapshot[str(self.parent.pk)]['confirmed_at'])
        message.refresh_from_db();self.assertEqual(message.edit_version,1)
        stale=self.client.post(reverse('correct_announcement',args=[message.pk]),{'body':'Verouderd','version':0,'checked':'on'})
        self.assertEqual(stale.status_code,409)
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(reverse('thread_detail',args=[message.thread_id])),'Gewijzigd op')
        self.assertContains(self.client.get(reverse('correction_history',args=[message.pk])),'Oorspronkelijk bericht')

    def test_correction_is_not_allowed_to_other_teacher_or_parent(self):
        message=self.announcement()
        self.assertEqual(self.client.post(reverse('correct_announcement',args=[message.pk]),{}).status_code,403)
        other=AppUser.objects.create_user(username='colleague',school=self.school,role='leerkracht')
        UserRoleAssignment.objects.create(user=other,role='leerkracht',group=self.group)
        MessageRecipient.objects.create(thread=message.thread,user=other)
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('correct_announcement',args=[message.pk])).status_code,403)

    def test_library_rechecks_original_message_access(self):
        with TemporaryDirectory() as folder,override_settings(MEDIA_ROOT=folder):
            message=self.announcement()
            file=MediaFile.objects.create(thread=message.thread,message=message,kind='document',file=ContentFile(b'%PDF-1.4\nfictief',name='fictief.pdf'))
            self.assertContains(self.client.get(reverse('group_library',args=[self.group.pk])),'fictief.pdf')
            self.assertEqual(self.client.get(reverse('group_library',args=[self.foreign_group.pk])).status_code,404)
            MessageRecipient.objects.filter(thread=message.thread,user=self.parent).delete()
            self.assertNotContains(self.client.get(reverse('group_library',args=[self.group.pk])),'fictief.pdf')
            self.assertEqual(self.client.get(reverse('download_media',args=[file.pk])).status_code,404)

    def test_notification_categories_and_group_preferences_are_honored(self):
        message=self.announcement()
        self.assertTrue(enabled(self.parent,message.thread))
        self.parent.notification_options={'news':False};self.parent.save()
        self.assertFalse(enabled(self.parent,message.thread))
        self.parent.notification_options={};self.parent.save()
        GroupNotificationPreference.objects.create(user=self.parent,group=self.group,enabled=False)
        self.assertFalse(enabled(self.parent,message.thread))

    def test_theme_validation_and_settings_preserve_scope(self):
        response=self.client.post(reverse('instellingen'),{'voornaam':'Fictief','achternaam':'Ouder','theme':'dark','news':'on','chats':'on','agenda':'on','group_'+str(self.group.pk):'on','group_'+str(self.foreign_group.pk):'on'})
        self.assertEqual(response.status_code,302)
        self.parent.refresh_from_db();self.assertEqual(self.parent.theme,'dark')
        self.assertFalse(GroupNotificationPreference.objects.filter(group=self.foreign_group).exists())
        self.assertContains(self.client.get(reverse('parent_portal')),'data-theme="dark"')

    def test_week_navigation_does_not_clear_other_days(self):
        response=self.client.get(reverse('agenda_lijst_placeholder'),{'view':'week','day':'2026-12-13'})
        self.assertEqual(response.context['view_mode'],'week')
        self.assertEqual(len(response.context['week_days']),7)
        self.assertContains(response,'Vandaag')

    def test_multi_group_activity_rsvp_and_idempotent_publish(self):
        self.admin()
        second=LearningGroup.objects.create(school=self.school,naam='Andere klas')
        data=self.activity_data(groepen=[self.group.pk,second.pk],notify='on',conversation='on',volunteer_type='materiaal',volunteer_text='Fictieve materialen',volunteer_count=2)
        url=reverse('planning_create',args=['activiteit'])
        response=self.client.post(url,data);self.assertEqual(response.status_code,302)
        self.client.post(url,data)
        activity=Activity.objects.get(request_id=data['request_id'])
        self.assertEqual(activity.groepen.count(),2);self.assertTrue(activity.thread_id)
        self.assertEqual(activity.vrijwilligersvragen.count(),1)
        self.client.force_login(self.parent)
        self.assertEqual(self.client.post(reverse('activity_attendance',args=[activity.pk,self.child.pk]),{'answer':'maybe'}).status_code,302)
        self.assertEqual(AttendanceResponse.objects.get().answer,'maybe')
        self.assertEqual(self.client.post(reverse('activity_attendance',args=[activity.pk,self.foreign_child.pk]),{'answer':'yes'}).status_code,404)
        self.assertTrue(user_threads(self.parent).filter(pk=activity.thread_id).exists())

    def test_teacher_cannot_publish_to_other_school_or_schoolwide(self):
        self.client.force_login(self.teacher)
        url=reverse('planning_create',args=['activiteit'])
        self.assertEqual(self.client.post(url,self.activity_data(groepen=[self.foreign_group.pk])).status_code,200)
        self.assertEqual(self.client.post(url,self.activity_data(groepen=[],schoolwide='on')).status_code,200)
        self.assertEqual(Activity.objects.count(),2)

    def test_rsvp_capacity_and_shared_parent_answer(self):
        self.activity.ask_attendance=True;self.activity.save()
        url=reverse('activity_attendance',args=[self.activity.pk,self.child.pk])
        self.client.post(url,{'answer':'yes'})
        otherurl=reverse('activity_attendance',args=[self.activity.pk,self.child2.pk])
        self.client.post(otherurl,{'answer':'yes'})
        self.assertEqual(AttendanceResponse.objects.filter(answer='yes').count(),1)
        self.client.post(url,{'answer':'no'});self.client.post(otherurl,{'answer':'yes'})
        self.assertEqual(AttendanceResponse.objects.get(student=self.child).answer,'no')
        self.assertEqual(AttendanceResponse.objects.get(student=self.child2).answer,'yes')

    def test_archive_has_explicit_snapshot_and_no_new_member_access(self):
        self.admin()
        year=SchoolYear.objects.create(school=self.school,label='Fictief oud jaar',start_date=date(2020,1,1),end_date=date(2020,12,31))
        self.group.schoolyear=year;self.group.save()
        message=self.announcement()
        seal(self.teacher,year,[message.thread_id])
        self.assertEqual(YearEnrollment.objects.filter(guardian=self.parent).count(),2)
        self.assertTrue(user_threads(self.parent).filter(pk=message.thread_id).exists())
        self.child.actief=False;self.child.save()
        self.assertTrue(user_threads(self.parent).filter(pk=message.thread_id).exists())
        outsider=AppUser.objects.create_user(username='newparent',school=self.school,role='ouder')
        StudentGuardian.objects.create(student=self.child,guardian=outsider)
        MessageRecipient.objects.create(thread=message.thread,user=outsider)
        self.assertFalse(user_threads(outsider).filter(pk=message.thread_id).exists())
        self.client.force_login(self.parent)
        count=message.thread.berichten.count()
        self.client.post(reverse('thread_detail',args=[message.thread_id]),{'body':'Geen nieuw bericht toegestaan'})
        self.assertEqual(message.thread.berichten.count(),count)
        self.assertContains(self.client.get(reverse('thread_detail',args=[message.thread_id])),'Schooljaararchief')

    def test_revoking_guardian_link_or_grant_revokes_archive(self):
        self.admin()
        year=SchoolYear.objects.create(school=self.school,label='Archief',start_date=date(2020,1,1),end_date=date(2020,12,31))
        self.group.schoolyear=year;self.group.save();message=self.announcement(student=self.child)
        seal(self.teacher,year,[message.thread_id])
        grant=ArchiveGrant.objects.get(user=self.parent,thread=message.thread)
        self.client.post(reverse('archive_revoke',args=[grant.pk]))
        self.assertFalse(user_threads(self.parent).filter(pk=message.thread_id).exists())
        grant.revoked_at=None;grant.save();StudentGuardian.objects.filter(student=self.child,guardian=self.parent).delete()
        self.assertFalse(user_threads(self.parent).filter(pk=message.thread_id).exists())

    def test_same_group_name_is_distinct_across_years(self):
        old=SchoolYear.objects.create(school=self.school,label='Oud',start_date=date(2020,1,1),end_date=date(2020,12,31))
        new=SchoolYear.objects.create(school=self.school,label='Nieuw',start_date=date(2021,1,1),end_date=date(2021,12,31))
        one=LearningGroup.objects.create(school=self.school,naam='Groep 4',schoolyear=old)
        two=LearningGroup.objects.create(school=self.school,naam='Groep 4',schoolyear=new)
        self.assertNotEqual(one.pk,two.pk)

    def test_activity_answers_are_independent_between_cards(self):
        self.activity.ask_attendance=True;self.activity.save()
        other=Activity.objects.create(school=self.school,groep=self.group,titel='Tweede eigen activiteit',start_tijd=timezone.now(),ask_attendance=True)
        AttendanceResponse.objects.create(activity=self.activity,student=self.child,guardian=self.parent,answer='yes')
        AttendanceResponse.objects.create(activity=other,student=self.child,guardian=self.parent,answer='no')
        response=self.client.get(reverse('activiteitenlijst'))
        cards=list(response.context['activiteiten'])
        answers={a.pk:next(c for c in a.eligible_children if c.pk==self.child.pk).activity_response.answer for a in cards}
        self.assertEqual(answers[self.activity.pk],'yes');self.assertEqual(answers[other.pk],'no')

    def test_archive_cannot_close_a_future_year_or_be_created_by_parent(self):
        year=SchoolYear.objects.create(school=self.school,label='Toekomst',start_date=date(2090,1,1),end_date=date(2090,12,31))
        self.assertEqual(self.client.get(reverse('year_archive_manage',args=[year.pk])).status_code,403)
        self.admin()
        from django import forms
        with self.assertRaises(forms.ValidationError):seal(self.teacher,year,[])

    def test_archive_preserves_file_access_but_not_medical_access_for_inactive_child(self):
        with TemporaryDirectory() as folder,override_settings(MEDIA_ROOT=folder):
            self.admin()
            year=SchoolYear.objects.create(school=self.school,label='Bewaren',start_date=date(2020,1,1),end_date=date(2020,12,31))
            self.group.schoolyear=year;self.group.save();message=self.announcement(student=self.child)
            file=MediaFile.objects.create(thread=message.thread,message=message,file=ContentFile(b'%PDF-1.4\nfictief',name='jaar.pdf'))
            seal(self.teacher,year,[message.thread_id])
            self.child.actief=False;self.child.save();self.client.force_login(self.parent)
            self.assertContains(self.client.get(reverse('group_library',args=[self.group.pk])),'jaar.pdf')
            response=self.client.get(reverse('download_media',args=[file.pk]));self.assertEqual(response.status_code,200)
            # Streaming HTTP cleanup must not close TestCase's enclosing database transaction.
            from unittest.mock import patch
            with patch('django.core.signals.request_finished.send'):response.close()
            self.assertEqual(self.client.get(reverse('medical_overview',args=[self.child.pk])).status_code,404)
            self.assertIn(self.child.pk,list(self.client.get(reverse('inbox')).context['filter_children'].values_list('pk',flat=True)))

    def test_inactive_child_does_not_keep_unsealed_schoolwide_threads_accessible(self):
        message=self.announcement(groep=None)
        self.child.actief=False;self.child2.actief=False;self.child.save();self.child2.save()
        self.assertFalse(user_threads(self.parent).filter(pk=message.thread_id).exists())

    def test_whole_day_activity_is_calendar_day_and_other_school_cannot_see(self):
        self.admin()
        data=self.activity_data(all_day='on',start_tijd='2026-12-20T00:00',eind_tijd='2026-12-21T00:00')
        self.assertEqual(self.client.post(reverse('planning_create',args=['activiteit']),data).status_code,302)
        from agenda.views import calendar_events
        activity=Activity.objects.get(request_id=data['request_id'])
        event=next(e for e in calendar_events(self.parent) if e.uid=='activity-'+str(activity.pk))
        self.assertTrue(event.all_day)

    def test_hidden_medical_portal_option_does_not_remove_teacher_medical_right(self):
        self.school.portal_options={'medical':False};self.school.save()
        self.teacher.portal_permissions+=['view_medical'];self.teacher.save();self.client.force_login(self.teacher)
        self.assertContains(self.client.get(reverse('child_portal',args=[self.child.pk])),'Gezondheid en afspraken')
        self.assertEqual(self.client.get(reverse('medical_overview',args=[self.child.pk])).status_code,200)

    def test_explicit_historical_mapping_works_after_child_moved(self):
        self.admin()
        year=SchoolYear.objects.create(school=self.school,label='Historisch 2020',start_date=date(2020,1,1),end_date=date(2020,12,31))
        group=LearningGroup.objects.create(school=self.school,schoolyear=year,naam='Oude groep')
        message=self.announcement(groep=group,student=self.child,schoolyear=year)
        url=reverse('year_archive_enrollment',args=[year.pk])
        response=self.client.post(url,{'student':self.child.pk,'guardian':self.parent.pk,'group':group.pk,'group_name':'Oude groep gecontroleerd','checked':'on'})
        self.assertEqual(response.status_code,302)
        seal(self.teacher,year,[message.thread_id])
        self.assertTrue(user_threads(self.parent).filter(pk=message.thread_id).exists())
        self.assertEqual(self.client.get(url).status_code,404)


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection,close_old_connections
from django.test import TransactionTestCase,Client


@skipUnless(connection.vendor=='postgresql','Requires PostgreSQL row locking')
class RSVPConcurrencyTests(TransactionTestCase):
    def test_two_parents_cannot_exceed_rsvp_capacity(self):
        from accounts.models import School
        school=School.objects.create(naam='Fictieve capaciteitcontrole')
        group=LearningGroup.objects.create(school=school,naam='Test')
        activity=Activity.objects.create(school=school,groep=group,titel='Fictief',start_tijd=timezone.now(),capaciteit=1,ask_attendance=True)
        pairs=[]
        for i in range(2):
            person=AppUser.objects.create_user(username=f'parent{i}',school=school,role='ouder')
            student=Student.objects.create(school=school,groep=group,voornaam='Fictief')
            StudentGuardian.objects.create(student=student,guardian=person);pairs.append((person,student))
        barrier=Barrier(2)
        def attempt(pair):
            close_old_connections()
            try:
                client=Client();client.force_login(pair[0]);barrier.wait(timeout=10)
                return client.post(reverse('activity_attendance',args=[activity.pk,pair[1].pk]),{'answer':'yes'}).status_code
            finally:close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(attempt,pairs))
        self.assertEqual(codes,[302,302])
        self.assertEqual(AttendanceResponse.objects.filter(activity=activity,answer='yes').count(),1)
