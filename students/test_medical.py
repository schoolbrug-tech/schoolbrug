import importlib
import uuid
from datetime import timedelta
from io import StringIO
from django.apps import apps
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser, LearningGroup
from accounts.permissions import can, default_portal_permissions
from students.models import Student
from students.medical_models import MedicalRecord, MedicalRevision, MedicalAccessLog


class MedicalTests(TestCase):
    setUp=regression.BoundaryTests.setUp

    def data(self,**changes):
        data={'category':'allergy','title':'Fictieve notenallergie','details':'Alleen fictieve testinformatie',
            'instructions':'Afstemmen met school','location':'Testkast','times':'',
            'parent_request':'unknown','start':'2026-01-01','end':'','check_date':'',
            'active':'on','base_version':0,'request_id':str(uuid.uuid4()),'checked':'on'}
        data.update(changes);return data

    def staff(self,permissions=None):
        self.teacher.portal_permissions=['view_pupils','view_medical','submit_medical','review_medical'] if permissions is None else permissions
        self.teacher.save();self.client.force_login(self.teacher)

    def proposal(self):
        self.client.post(reverse('medical_propose',args=[self.child.pk]),self.data())
        return MedicalRevision.objects.latest('pk')

    def review_data(self,**changes):
        data={'decision':'accepted','school_arrangement':'information','review_note':'Met ouder doorgenomen; fictieve test.','checked':'on'}
        data.update(changes);return data

    def test_parent_submit_is_visible_pending_but_not_current(self):
        revision=self.proposal()
        self.assertEqual(revision.record.version,0)
        self.assertEqual(revision.status,'pending')
        response=self.client.get(reverse('medical_overview',args=[self.child.pk]))
        self.assertContains(response,'Fictieve notenallergie')
        self.assertContains(response,'nog niet doorgenomen')
        self.assertIn('no-store',response['Cache-Control'])
        self.assertEqual(response['Referrer-Policy'],'no-referrer')
        self.assertTrue(MedicalAccessLog.objects.filter(actor=self.parent,action='view').exists())

    def test_parent_cannot_review_even_with_forged_permissions(self):
        revision=self.proposal()
        self.parent.portal_permissions=['view_medical','review_medical'];self.parent.save()
        response=self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data())
        self.assertEqual(response.status_code,403)
        revision.refresh_from_db();self.assertEqual(revision.status,'pending')

    def test_unrelated_parent_and_foreign_school_never_read(self):
        revision=self.proposal()
        other=AppUser.objects.create_user(username='otherparent',school=self.school,role='ouder')
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('medical_revision',args=[self.child.pk,revision.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('medical_overview',args=[self.foreign_child.pk])).status_code,404)
        self.assertEqual(self.client.post(reverse('medical_propose',args=[self.child.pk]),self.data()).status_code,404)

    def test_permissions_are_separate_and_off_by_default(self):
        for action in ('view_medical','submit_medical','review_medical'): self.assertNotIn(action,default_portal_permissions())
        self.staff([])
        self.assertEqual(self.client.get(reverse('medical_overview',args=[self.child.pk])).status_code,403)
        self.staff(['view_pupils','view_medical'])
        self.assertEqual(self.client.get(reverse('medical_overview',args=[self.child.pk])).status_code,200)
        self.assertEqual(self.client.post(reverse('medical_propose',args=[self.child.pk]),self.data()).status_code,403)
        self.teacher.role='leiding';self.teacher.portal_permissions=[];self.teacher.save()
        self.assertFalse(can(self.teacher,'view_medical'))

    def test_staff_cannot_escape_group_or_school(self):
        self.staff()
        group=LearningGroup.objects.create(school=self.school,naam='Andere klas')
        child=Student.objects.create(school=self.school,groep=group,voornaam='Andere leerling')
        for target in (child,self.foreign_child):
            self.assertEqual(self.client.get(reverse('medical_overview',args=[target.pk])).status_code,404)
            self.assertEqual(self.client.post(reverse('medical_propose',args=[target.pk]),self.data()).status_code,404)

    def test_review_accepts_and_records_source_arrangement_and_access(self):
        revision=self.proposal();self.staff()
        response=self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data())
        self.assertEqual(response.status_code,302)
        revision.refresh_from_db();revision.record.refresh_from_db()
        self.assertEqual(revision.status,'accepted');self.assertEqual(revision.record.version,1)
        self.assertEqual(revision.reviewer,self.teacher);self.assertEqual(revision.author,self.parent)
        self.assertTrue(MedicalAccessLog.objects.filter(action='accepted',revision_id=revision.pk).exists())
        response=self.client.get(reverse('medical_overview',args=[self.child.pk]))
        self.assertContains(response,'Alleen informatie ontvangen')

    def test_rejection_does_not_change_current(self):
        revision=self.proposal();self.staff()
        self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data(decision='rejected'))
        revision.record.refresh_from_db();revision.refresh_from_db()
        self.assertEqual(revision.record.data,{});self.assertEqual(revision.status,'rejected')

    def test_stale_review_and_stale_edit_never_overwrite(self):
        first=self.proposal();self.staff()
        self.client.post(reverse('medical_edit',args=[self.child.pk,first.record_id]),self.data(title='Andere melding'))
        second=MedicalRevision.objects.latest('pk')
        self.client.post(reverse('medical_revision',args=[self.child.pk,first.pk]),self.review_data())
        response=self.client.post(reverse('medical_revision',args=[self.child.pk,second.pk]),self.review_data())
        self.assertEqual(response.status_code,409)
        self.assertEqual(self.client.post(reverse('medical_edit',args=[self.child.pk,first.record_id]),self.data()).status_code,409)
        first.record.refresh_from_db();self.assertEqual(first.record.data['title'],'Fictieve notenallergie')

    def test_submission_and_review_are_idempotent(self):
        data=self.data();url=reverse('medical_propose',args=[self.child.pk])
        self.client.post(url,data);self.client.post(url,data)
        self.assertEqual(MedicalRevision.objects.count(),1)
        revision=MedicalRevision.objects.get();self.staff()
        url=reverse('medical_revision',args=[self.child.pk,revision.pk])
        self.client.post(url,self.review_data());self.client.post(url,self.review_data())
        revision.record.refresh_from_db();self.assertEqual(revision.record.version,1)

    def test_medication_needs_instruction_and_parent_request_for_agreement(self):
        url=reverse('medical_propose',args=[self.child.pk])
        self.assertContains(self.client.post(url,self.data(category='medicine',instructions='')),'Vermeld de aangeleverde instructie')
        self.client.post(url,self.data(category='medicine'))
        revision=MedicalRevision.objects.get();self.staff()
        self.assertContains(self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data(school_arrangement='agreed')),'zonder een vastgelegd ouderverzoek')

    def test_access_revocation_takes_effect_on_next_request(self):
        revision=self.proposal()
        self.child.verzorgers.filter(guardian=self.parent).delete()
        self.assertEqual(self.client.get(reverse('medical_revision',args=[self.child.pk,revision.pk])).status_code,404)

    def test_revision_ids_must_belong_to_url_child(self):
        revision=self.proposal()
        self.assertEqual(self.client.get(reverse('medical_revision',args=[self.child2.pk,revision.pk])).status_code,404)

    def test_review_reasons_and_confirmation_required(self):
        revision=self.proposal();self.staff()
        data=self.review_data(review_note='',checked='')
        response=self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),data)
        self.assertEqual(response.status_code,200)
        revision.refresh_from_db();self.assertEqual(revision.status,'pending')

    def test_withdrawal_is_reviewed_and_preserves_history(self):
        revision=self.proposal();self.staff()
        self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data())
        self.client.force_login(self.parent)
        self.client.post(reverse('medical_edit',args=[self.child.pk,revision.record_id]),self.data(base_version=1,active=''))
        change=MedicalRevision.objects.latest('pk');revision.record.refresh_from_db()
        self.assertTrue(revision.record.active)
        self.staff();self.client.post(reverse('medical_revision',args=[self.child.pk,change.pk]),self.review_data())
        revision.record.refresh_from_db();self.assertFalse(revision.record.active)
        self.assertEqual(revision.record.revisions.count(),2)

    def test_queue_is_scoped_and_parent_is_denied(self):
        revision=self.proposal()
        self.assertEqual(self.client.get(reverse('medical_queue')).status_code,403)
        self.staff()
        response=self.client.get(reverse('medical_queue'))
        self.assertContains(response,self.child.voornaam)
        self.assertNotContains(response,'Fictieve notenallergie')
        self.assertTrue(MedicalAccessLog.objects.filter(action='queue').exists())

    def test_access_audit_and_legacy_are_admin_only(self):
        self.child.medische_info={'test':'Fictieve bestaande allergie'};self.child.save()
        self.staff()
        for route in ('medical_access_history','medical_legacy'):
            self.assertEqual(self.client.get(reverse(route,args=[self.child.pk])).status_code,403)
        self.teacher.role='beheerder';self.teacher.save()
        response=self.client.get(reverse('medical_legacy',args=[self.child.pk]))
        self.assertContains(response,'Fictieve bestaande allergie')
        self.assertTrue(MedicalAccessLog.objects.filter(action='legacy_view').exists())

    def test_legacy_import_preserves_original_and_creates_pending_once(self):
        self.child.medische_info={'allergie':'Fictieve waarde'};self.child.save()
        migration=importlib.import_module('students.migrations.0007_import_existing_health')
        from types import SimpleNamespace
        editor=SimpleNamespace(connection=connection)
        migration.import_existing(apps,editor);migration.import_existing(apps,editor)
        record=MedicalRecord.objects.get(student=self.child)
        self.assertTrue(record.imported_legacy)
        self.assertEqual(record.revisions.count(),1)
        self.assertEqual(record.revisions.get().status,'pending')
        self.child.refresh_from_db();self.assertEqual(self.child.medische_info,{'allergie':'Fictieve waarde'})

    def test_retention_is_dry_run_and_preserves_current_pending_and_other_school(self):
        revision=self.proposal();self.staff()
        self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data())
        self.client.post(reverse('medical_edit',args=[self.child.pk,revision.record_id]),self.data(base_version=1,title='Nieuw actueel'))
        new=MedicalRevision.objects.latest('pk')
        self.client.post(reverse('medical_revision',args=[self.child.pk,new.pk]),self.review_data())
        self.client.post(reverse('medical_edit',args=[self.child.pk,revision.record_id]),self.data(base_version=2,title='Open voorstel'))
        old=timezone.now()-timedelta(days=400)
        MedicalRevision.objects.filter(status='accepted').update(reviewed_at=old)
        MedicalAccessLog.objects.all().update(created_at=old)
        args=['--school-id',str(self.school.pk),'--history-days','365','--audit-days','180']
        call_command('prune_medical_history',*args,stdout=StringIO())
        revision.refresh_from_db();self.assertIsNone(revision.redacted_at)
        call_command('prune_medical_history',*args,'--apply',stdout=StringIO())
        revision.refresh_from_db();new.refresh_from_db()
        self.assertIsNotNone(revision.redacted_at);self.assertEqual(revision.proposed,{})
        self.assertIsNone(new.redacted_at)
        self.assertTrue(MedicalRevision.objects.filter(status='pending').exists())
        self.assertFalse(MedicalAccessLog.objects.exists())

    def test_expired_records_show_review_warning_not_automatic_medication_instructions(self):
        record=MedicalRecord.objects.create(student=self.child,version=1,data={'title':'Fictieve afspraak','end':'2000-01-01','check_date':'2000-01-01'})
        response=self.client.get(reverse('medical_overview',args=[self.child.pk]))
        self.assertContains(response,'Einddatum verstreken')
        self.assertContains(response,'Controledatum bereikt')

    def test_medical_operations_never_generate_message_pushes(self):
        from communication.models import Message, PendingPush
        revision=self.proposal();self.staff()
        self.client.post(reverse('medical_revision',args=[self.child.pk,revision.pk]),self.review_data())
        self.assertFalse(Message.objects.exists());self.assertFalse(PendingPush.objects.exists())

    def test_retention_preserves_other_school_and_pending_legacy(self):
        old=timezone.now()-timedelta(days=400)
        event=MedicalAccessLog.objects.create(student=self.foreign_child,actor=self.parent,action='view')
        MedicalAccessLog.objects.filter(pk=event.pk).update(created_at=old)
        self.child.medische_info={'test':'Fictief'};self.child.save()
        migration=importlib.import_module('students.migrations.0007_import_existing_health')
        from types import SimpleNamespace
        migration.import_existing(apps,SimpleNamespace(connection=connection))
        args=['--school-id',str(self.school.pk),'--history-days','365','--audit-days','180','--clear-reviewed-legacy','--apply']
        call_command('prune_medical_history',*args,stdout=StringIO())
        self.child.refresh_from_db()
        self.assertEqual(self.child.medische_info,{'test':'Fictief'})
        self.assertTrue(MedicalAccessLog.objects.filter(pk=event.pk).exists())

    def test_admin_general_student_form_does_not_expose_legacy_health(self):
        from django.contrib.admin.sites import AdminSite
        from django.test import RequestFactory
        from students.admin import StudentAdmin
        self.teacher.is_superuser=True;self.teacher.is_staff=True;self.teacher.save()
        request=RequestFactory().get('/admin/students/student/');request.user=self.teacher
        form=StudentAdmin(Student,AdminSite()).get_form(request,self.child)
        self.assertNotIn('medische_info',form.base_fields)


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import close_old_connections
from django.test import TransactionTestCase, Client


@skipUnless(connection.vendor=='postgresql','Requires PostgreSQL row locks')
class MedicalConcurrencyTests(TransactionTestCase):
    def test_two_reviewers_cannot_overwrite_each_other(self):
        from accounts.models import School
        school=School.objects.create(naam='Fictieve medische gelijktijdigheid')
        group=LearningGroup.objects.create(school=school,naam='A')
        child=Student.objects.create(school=school,groep=group,voornaam='Fictief')
        reviewers=[AppUser.objects.create_user(username=f'reviewer{i}',school=school,role='beheerder') for i in range(2)]
        record=MedicalRecord.objects.create(student=child)
        changes=[MedicalRevision.objects.create(record=record,author=reviewers[i],base_version=0,
            proposed={'category':'allergy','title':f'Voorstel {i}','details':'Test','active':True}) for i in range(2)]
        barrier=Barrier(2)
        def attempt(i):
            close_old_connections()
            try:
                client=Client();client.force_login(reviewers[i]);barrier.wait(timeout=10)
                return client.post(reverse('medical_revision',args=[child.pk,changes[i].pk]),
                    {'decision':'accepted','school_arrangement':'information','review_note':'Fictieve controle','checked':'on'}).status_code
            finally:close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(attempt,range(2)))
        self.assertEqual(sorted(statuses),[302,409])
        record.refresh_from_db();self.assertEqual(record.version,1)
        self.assertEqual(MedicalRevision.objects.filter(status='accepted').count(),1)
        self.assertEqual(MedicalRevision.objects.filter(status='pending').count(),1)
