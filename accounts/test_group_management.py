from datetime import date
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser,LearningGroup,SchoolYear,UserRoleAssignment,SchoolUpdate
from accounts.group_management import state
from accounts.access import groups_for,students_for_staff
from students.models import StudentGuardian
from students.medical_models import MedicalRecord
from students.dossier_models import StudentResult
from communication.models import MessageThread,MessageRecipient
from communication.access import user_threads


class GroupManagementTests(TestCase):
    setUp=regression.BoundaryTests.setUp

    def admin(self):
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)

    def data(self,group=None,**changes):
        group=group or self.group
        data={'name':group.naam,'position':group.position,'schoolyear':group.schoolyear_id or '',
            'parent_chat_mode':'parents_only','signature':state(group),'checked':'on'}
        data.update(changes);return data

    def target(self):return LearningGroup.objects.create(school=self.school,naam='Groep 2A')

    def preview(self,target=None):
        target=target or self.target()
        response=self.client.post(reverse('setup_group_roster',args=[self.group.pk]),{'pupils':[self.child.pk],'target':target.pk})
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'Controleer de nieuwe indeling')
        return response.context['token'],target

    def test_natural_order_in_query_navigation_dashboard_and_form(self):
        names=['Groep 10A','Groep 2B','Groep 1B','Groep 2','1','Groep 1A','Groep 2A']
        for name in names:LearningGroup.objects.create(school=self.school,naam=name)
        self.admin()
        expected=['1','Groep 1A','Groep 1B','Groep 2','Groep 2A','Groep 2B','Groep 10A','A']
        self.assertEqual(list(groups_for(self.teacher).values_list('naam',flat=True)),expected)
        for name,context in [('home','groepen'),('setup_groups','groups')]:
            response=self.client.get(reverse(name))
            self.assertEqual([g.naam for g in response.context[context]],expected)
        response=self.client.get(reverse('setup_staff'))
        self.assertEqual(list(response.context['form'].fields['groups'].queryset.values_list('naam',flat=True)),expected)

    def test_natural_key_updates_on_rename_with_update_fields(self):
        group=self.target();old=group.sort_name
        group.naam='Groep 1A';group.save(update_fields=['naam']);group.refresh_from_db()
        self.assertNotEqual(group.sort_name,old)

    def test_rank_form_controls_all_group_lists_and_detects_stale_list(self):
        self.admin();target=self.target();url=reverse('setup_group_order')
        response=self.client.get(url);signature=response.context['form'].initial['signature']
        data={'signature':signature,'group_'+str(self.group.pk):1,'group_'+str(target.pk):200}
        self.assertEqual(self.client.post(url,data).status_code,302)
        self.assertEqual(groups_for(self.teacher).first(),self.group)
        self.assertEqual(self.client.post(url,data).status_code,409)
        self.assertEqual(self.foreign_group.position,100)

    def test_rename_keeps_group_identity_guardians_and_results(self):
        self.admin();result=StudentResult.objects.create(student=self.child,subject='Fictief',title='Test',value='Goed')
        from communication.models import ClassParentChat
        thread=MessageThread.objects.create(school=self.school,groep=self.group,kind='ouderchat',title='Ouderchat A')
        ClassParentChat.objects.create(group=self.group,thread=thread,mode='parents_only')
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        old_count=self.child.verzorgers.count()
        response=self.client.post(reverse('setup_group_edit',args=[self.group.pk]),self.data(name='Groep 1A'))
        self.assertEqual(response.status_code,302);self.group.refresh_from_db();self.child.refresh_from_db()
        self.assertEqual(self.group.naam,'Groep 1A');self.assertEqual(self.child.groep_id,self.group.pk)
        self.assertEqual(self.child.verzorgers.count(),old_count);result.refresh_from_db();self.assertEqual(result.student_id,self.child.pk)
        thread.refresh_from_db();self.assertIn('Groep 1A',thread.title);self.assertTrue(thread.ontvangers.filter(user=self.parent).exists())

    def test_edit_assigns_only_own_staff_and_rejects_duplicate_name(self):
        self.admin();member=AppUser.objects.create_user(username='duo',school=self.school,role='leerkracht')
        foreign=AppUser.objects.create_user(username='foreign',school=self.other,role='leerkracht')
        url=reverse('setup_group_edit',args=[self.group.pk])
        self.client.post(url,self.data(teachers=[foreign.pk]));self.assertFalse(UserRoleAssignment.objects.filter(user=foreign,group=self.group).exists())
        self.assertEqual(self.client.post(url,self.data(teachers=[member.pk])).status_code,302)
        self.assertTrue(UserRoleAssignment.objects.filter(user=member,group=self.group).exists())
        self.target();self.group.refresh_from_db()
        response=self.client.post(url,self.data(name='groep 2a',teachers=[member.pk]))
        self.assertTrue(response.context['form'].errors);self.group.refresh_from_db();self.assertEqual(self.group.naam,'A')

    def test_stale_group_edit_does_not_overwrite_newer_name(self):
        self.admin();data=self.data(name='Verouderd')
        self.group.naam='Nieuw';self.group.save()
        self.assertEqual(self.client.post(reverse('setup_group_edit',args=[self.group.pk]),data).status_code,409)
        self.group.refresh_from_db();self.assertEqual(self.group.naam,'Nieuw')

    def test_preview_does_not_move_then_confirmation_preserves_private_child_data(self):
        self.admin();record=MedicalRecord.objects.create(student=self.child,version=1,data={'title':'Fictieve gezondheidsafspraak'})
        result=StudentResult.objects.create(student=self.child,subject='Fictief',title='Test',value='7')
        self.child.photo='private/fake-photo.jpg';self.child.save(update_fields=['photo'])
        year=SchoolYear.objects.create(school=self.school,label='Leerlingjaar',start_date=date(2026,1,1),end_date=date(2026,12,31))
        self.child.schoolyear=year;self.child.save(update_fields=['schoolyear'])
        token,target=self.preview();self.child.refresh_from_db();self.assertEqual(self.child.groep,self.group)
        response=self.client.post(reverse('setup_group_move',args=[self.group.pk]),{'token':token,'checked':'on'})
        self.assertEqual(response.status_code,302);self.child.refresh_from_db();self.assertEqual(self.child.groep,target)
        self.assertEqual(self.child.photo.name,'private/fake-photo.jpg')
        self.assertEqual(self.child.schoolyear,year)
        self.assertTrue(StudentGuardian.objects.filter(student=self.child,guardian=self.parent).exists())
        record.refresh_from_db();result.refresh_from_db();self.assertEqual(record.student,self.child);self.assertEqual(result.student,self.child)
        self.assertTrue(SchoolUpdate.objects.filter(student=self.child,kind='Klasindeling gecorrigeerd',actor=self.teacher).exists())
        self.assertEqual(self.client.post(reverse('setup_group_move',args=[self.group.pk]),{'token':token,'checked':'on'}).status_code,409)

    def test_move_rechecks_group_rights_for_previous_teacher_and_parent(self):
        old_teacher=AppUser.objects.create_user(username='old-teacher',school=self.school,role='leerkracht')
        UserRoleAssignment.objects.create(user=old_teacher,role='leerkracht',group=self.group)
        thread=MessageThread.objects.create(school=self.school,groep=self.group,title='Oude klas',kind='mededeling')
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        self.child2.actief=False;self.child2.save(update_fields=['actief'])
        self.admin();token,target=self.preview()
        self.client.post(reverse('setup_group_move',args=[self.group.pk]),{'token':token,'checked':'on'})
        self.assertFalse(students_for_staff(old_teacher).filter(pk=self.child.pk).exists())
        self.assertFalse(groups_for(self.parent).filter(pk=self.group.pk).exists())
        self.assertTrue(groups_for(self.parent).filter(pk=target.pk).exists())
        self.assertFalse(user_threads(self.parent).filter(pk=thread.pk).exists())

    def test_move_rejects_missing_confirmation_tampering_and_stale_child(self):
        self.admin();token,target=self.preview();url=reverse('setup_group_move',args=[self.group.pk])
        self.assertEqual(self.client.post(url,{'token':token}).status_code,400)
        self.assertEqual(self.client.post(url,{'token':token+'bad','checked':'on'}).status_code,400)
        self.child.voornaam='Intussen aangepast';self.child.save(update_fields=['voornaam','updated_at'])
        self.assertEqual(self.client.post(url,{'token':token,'checked':'on'}).status_code,409)
        self.child.refresh_from_db();self.assertEqual(self.child.groep,self.group)

    def test_other_school_and_other_year_are_not_move_destinations(self):
        self.admin();year=SchoolYear.objects.create(school=self.school,label='Volgend',start_date=date(2027,8,1),end_date=date(2028,7,31))
        future=LearningGroup.objects.create(school=self.school,naam='Volgend',schoolyear=year)
        for target in (future,self.foreign_group):
            response=self.client.post(reverse('setup_group_roster',args=[self.group.pk]),{'pupils':[self.child.pk],'target':target.pk})
            self.assertTrue(response.context['form'].errors)
        response=self.client.post(reverse('setup_group_roster',args=[self.group.pk]),{'pupils':[self.foreign_child.pk],'target':self.target().pk})
        self.assertTrue(response.context['form'].errors)

    def test_parent_teacher_cannot_manage_and_foreign_group_is_hidden(self):
        for actor in (self.parent,self.teacher):
            self.client.force_login(actor)
            for name in ('setup_group_edit','setup_group_roster'):
                self.assertEqual(self.client.get(reverse(name,args=[self.group.pk])).status_code,403)
            self.assertEqual(self.client.get(reverse('setup_group_order')).status_code,403)
        self.admin()
        self.assertEqual(self.client.get(reverse('setup_group_edit',args=[self.foreign_group.pk])).status_code,404)

    def test_archived_group_cannot_be_edited_or_used_for_corrections(self):
        self.admin();year=SchoolYear.objects.create(school=self.school,label='Archief',start_date=date(2020,1,1),end_date=date(2020,12,31),sealed_at=timezone.now())
        self.group.schoolyear=year;self.group.save(update_fields=['schoolyear'])
        for name in ('setup_group_edit','setup_group_roster'):
            self.assertEqual(self.client.get(reverse(name,args=[self.group.pk])).status_code,404)

    def test_existing_year_with_pupils_cannot_be_rewritten(self):
        self.admin()
        years=[SchoolYear.objects.create(school=self.school,label=str(i),start_date=date(i,1,1),end_date=date(i,12,31)) for i in (2026,2027)]
        self.group.schoolyear=years[0];self.group.save(update_fields=['schoolyear'])
        response=self.client.post(reverse('setup_group_edit',args=[self.group.pk]),self.data(schoolyear=years[1].pk))
        self.assertTrue(response.context['form'].errors);self.group.refresh_from_db();self.assertEqual(self.group.schoolyear,years[0])

    def test_only_confirmed_truly_empty_group_can_be_deleted(self):
        self.admin();empty=self.target();url=reverse('setup_group_delete',args=[empty.pk])
        self.assertEqual(self.client.get(url).status_code,405)
        self.client.post(url,{});self.assertTrue(LearningGroup.objects.filter(pk=empty.pk).exists())
        self.client.post(reverse('setup_group_delete',args=[self.group.pk]),{'checked':'on'})
        self.assertTrue(LearningGroup.objects.filter(pk=self.group.pk).exists())
        self.client.post(url,{'checked':'on'});self.assertFalse(LearningGroup.objects.filter(pk=empty.pk).exists())


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection,close_old_connections
from django.test import TransactionTestCase,Client


@skipUnless(connection.vendor=='postgresql','Requires PostgreSQL row locking')
class GroupMoveConcurrencyTests(TransactionTestCase):
    setUp=regression.BoundaryTests.setUp

    def test_same_preview_cannot_move_and_log_twice(self):
        self.teacher.role='beheerder';self.teacher.save();self.client.force_login(self.teacher)
        target=LearningGroup.objects.create(school=self.school,naam='Doel')
        response=self.client.post(reverse('setup_group_roster',args=[self.group.pk]),{'pupils':[self.child.pk],'target':target.pk})
        token=response.context['token'];barrier=Barrier(2)
        def attempt(number):
            close_old_connections()
            try:
                client=Client();client.force_login(self.teacher);barrier.wait(timeout=10)
                return client.post(reverse('setup_group_move',args=[self.group.pk]),{'token':token,'checked':'on'}).status_code
            finally:close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:codes=list(pool.map(attempt,range(2)))
        self.assertEqual(sorted(codes),[302,409]);self.child.refresh_from_db();self.assertEqual(self.child.groep,target)
        self.assertEqual(SchoolUpdate.objects.filter(student=self.child,kind='Klasindeling gecorrigeerd').count(),1)
