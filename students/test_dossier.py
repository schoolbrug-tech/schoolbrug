import io
import uuid
from tempfile import TemporaryDirectory
from PIL import Image
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser, LearningGroup, UserRoleAssignment
from accounts.permissions import default_portal_permissions
from students.models import Student, StudentGuardian, StudentResult, DossierFile


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DossierTests(TestCase):
    def setUp(self):
        regression.BoundaryTests.setUp(self)
        self.teacher.portal_permissions += ['view_dossiers', 'manage_results', 'manage_dossier_files']
        self.teacher.save()
        self.peer = AppUser.objects.create_user(username='peer', school=self.school, role='ouder')
        self.peer_child = Student.objects.create(school=self.school, groep=self.group, voornaam='AnderKind')
        StudentGuardian.objects.create(student=self.peer_child, guardian=self.peer)
        self.other_group = LearningGroup.objects.create(school=self.school, naam='Andere eigen-schoolgroep')
        self.other_child = Student.objects.create(school=self.school, groep=self.other_group, voornaam='AndereKlas')
        self.storage = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.storage.name)
        self.settings_override.enable()
        self.addCleanup(self.storage.cleanup)
        self.addCleanup(self.settings_override.disable)

    def result(self, student=None, **kwargs):
        return StudentResult.objects.create(student=student or self.child, subject='Rekenen', title='Toets breuken',
            value='8,5', created_by=self.teacher, updated_by=self.teacher, **kwargs)

    def file(self, student=None, result=None, **kwargs):
        return DossierFile.objects.create(student=student or self.child, result=result, title='Toetsblad',
            file=SimpleUploadedFile('toets.pdf', b'%PDF-1.4 fictional test'), created_by=self.teacher, **kwargs)

    def result_data(self, **kwargs):
        return {'subject':'Rekenen', 'title':'Toets breuken', 'value':'8,5', 'note':'Goed gedaan',
                'date':timezone.localdate().isoformat(), 'submission_key':str(uuid.uuid4()), **kwargs}

    def class_data(self, **kwargs):
        return {'subject':'Taal', 'title':'Dictee', 'date':timezone.localdate().isoformat(),
            'pupils-TOTAL_FORMS':'2', 'pupils-INITIAL_FORMS':'0', 'pupils-MIN_NUM_FORMS':'0', 'pupils-MAX_NUM_FORMS':'300',
            'pupils-0-student':self.child.pk, 'pupils-0-value':'9', 'pupils-0-note':'Netjes gewerkt',
            'pupils-1-student':self.child2.pk, 'pupils-1-value':'voldoende', 'pupils-1-note':'', **kwargs}

    def test_parent_sees_own_result_but_not_other_child_same_class_or_school(self):
        self.result()
        self.result(self.peer_child)
        url=reverse('student_dossier',args=[self.child.pk])
        response=self.client.get(url)
        self.assertContains(response,'Toets breuken')
        self.assertContains(response,'8,5')
        self.assertNotContains(response,'Resultaat toevoegen')
        self.assertIn('no-store',response['Cache-Control'])
        for child in (self.peer_child,self.foreign_child):
            self.assertEqual(self.client.get(reverse('student_dossier',args=[child.pk])).status_code,404)

    def test_parent_cannot_upload_edit_withdraw_or_batch_post(self):
        result=self.result()
        for name,args,data in [
            ('student_result_create',[self.child.pk],self.result_data()),
            ('student_result_edit',[self.child.pk,result.pk],self.result_data()),
            ('dossier_file_upload',[self.child.pk],{}),
            ('dossier_visibility',[self.child.pk,'result',result.pk],{'withdrawn':'1'}),
            ('class_results',[self.group.pk],self.class_data())]:
            self.assertEqual(self.client.post(reverse(name,args=args),data).status_code,403)
        result.refresh_from_db()
        self.assertFalse(result.withdrawn)
        self.assertEqual(StudentResult.objects.count(),1)

    def test_teacher_writes_only_own_groups_and_new_rights_are_opt_in(self):
        self.assertNotIn('view_dossiers',default_portal_permissions())
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse('student_result_create',args=[self.child.pk]),self.result_data()).status_code,302)
        for child in (self.other_child,self.foreign_child):
            self.assertEqual(self.client.post(reverse('student_result_create',args=[child.pk]),self.result_data()).status_code,404)
        self.teacher.portal_permissions.remove('manage_results');self.teacher.save()
        self.assertEqual(self.client.get(reverse('student_dossier',args=[self.child.pk])).status_code,200)
        self.assertEqual(self.client.post(reverse('student_result_create',args=[self.child.pk]),self.result_data()).status_code,403)

    def test_profile_right_and_dossier_right_are_both_required(self):
        self.client.force_login(self.teacher)
        for permission in ('view_pupils','view_dossiers'):
            before=self.teacher.portal_permissions[:]
            self.teacher.portal_permissions.remove(permission);self.teacher.save()
            self.assertEqual(self.client.get(reverse('student_dossier',args=[self.child.pk])).status_code,403)
            self.teacher.portal_permissions=before;self.teacher.save()

    def test_admin_can_write_all_own_school_groups_without_being_recipient(self):
        admin=AppUser.objects.create_user(username='admin',school=self.school,role='beheerder')
        self.client.force_login(admin)
        self.assertEqual(self.client.post(reverse('student_result_create',args=[self.other_child.pk]),self.result_data()).status_code,302)
        self.assertEqual(self.client.get(reverse('student_dossier',args=[self.foreign_child.pk])).status_code,404)

    def test_leiding_cannot_add_results_or_files(self):
        user=AppUser.objects.create_user(username='leiding',school=self.school,role='leiding')
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('dossier_file_upload',args=[self.child.pk])).status_code,403)
        self.assertEqual(self.client.post(reverse('student_result_create',args=[self.child.pk]),self.result_data()).status_code,403)

    def test_result_submission_is_idempotent_and_forged_student_is_ignored(self):
        self.client.force_login(self.teacher)
        data=self.result_data(student=self.foreign_child.pk,created_by=self.peer.pk)
        for _ in range(2):self.client.post(reverse('student_result_create',args=[self.child.pk]),data)
        result=StudentResult.objects.get()
        self.assertEqual(result.student,self.child)
        self.assertEqual(result.created_by,self.teacher)

    def test_result_edit_is_scoped_to_child_and_marks_editor(self):
        result=self.result()
        self.client.force_login(self.teacher)
        self.client.post(reverse('student_result_edit',args=[self.child.pk,result.pk]),self.result_data(value='voldoende'))
        result.refresh_from_db();self.assertEqual(result.value,'voldoende')
        self.assertEqual(result.updated_by,self.teacher)
        self.assertEqual(self.client.post(reverse('student_result_edit',args=[self.child2.pk,result.pk]),self.result_data()).status_code,404)

    def test_file_download_rechecks_links_class_assignment_and_withdrawal(self):
        file=self.file()
        url=reverse('dossier_file_download',args=[file.pk])
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(b''.join(response.streaming_content),b'%PDF-1.4 fictional test')
        self.assertIn('toets.pdf',response['Content-Disposition'])
        self.assertIn('no-store',response['Cache-Control'])
        self.client.force_login(self.peer);self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(self.parent)
        StudentGuardian.objects.filter(student=self.child,guardian=self.parent).delete()
        self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(self.teacher)
        UserRoleAssignment.objects.filter(user=self.teacher).delete()
        self.assertEqual(self.client.get(url).status_code,404)

    def test_photo_is_sanitized_and_uses_actual_jpeg_extension(self):
        self.client.force_login(self.teacher)
        output=io.BytesIO();Image.new('RGB',(16,16),'blue').save(output,'PNG')
        url=reverse('dossier_file_upload',args=[self.child.pk])
        response=self.client.post(url,{'title':'Werkstuk','date':timezone.localdate().isoformat(),'checked':'on',
            'submission_key':str(uuid.uuid4()),'file':SimpleUploadedFile('werkstuk.png',output.getvalue(),content_type='image/png')})
        self.assertEqual(response.status_code,302)
        file=DossierFile.objects.get()
        self.assertEqual(file.kind,'photo');self.assertEqual(file.original_name,'werkstuk.jpg')
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(reverse('student_dossier',args=[self.child.pk]),{'tab':'photos'}),'Werkstuk')
        response=self.client.get(reverse('dossier_file_download',args=[file.pk]),{'preview':'1'})
        self.assertEqual(response['Content-Type'],'image/jpeg')
        with Image.open(io.BytesIO(b''.join(response.streaming_content))) as photo:self.assertFalse(photo.getexif())

    def test_upload_rejects_foreign_result_wrong_type_oversize_and_unchecked(self):
        self.client.force_login(self.teacher)
        result=self.result(self.peer_child)
        url=reverse('dossier_file_upload',args=[self.child.pk])
        base={'title':'Bijlage','date':timezone.localdate().isoformat(),'submission_key':str(uuid.uuid4()),'checked':'on'}
        cases=[{'result':result.pk,'file':SimpleUploadedFile('toets.pdf',b'%PDF-1.4')},
               {'file':SimpleUploadedFile('script.html',b'<script>test</script>')},
               {'file':SimpleUploadedFile('te-groot.pdf',b'%PDF-'+b'0'*(10*1024*1024))},
               {'checked':'','file':SimpleUploadedFile('toets.pdf',b'%PDF-1.4')}]
        for extra in cases:self.assertEqual(self.client.post(url,{**base,**extra}).status_code,200)
        self.assertFalse(DossierFile.objects.exists())

    def test_file_model_rejects_link_to_other_child_result(self):
        with self.assertRaises(ValidationError):self.file(result=self.result(self.peer_child))

    def test_withdraw_result_hides_result_and_linked_file_without_deletion(self):
        result=self.result();file=self.file(result=result)
        url=reverse('dossier_visibility',args=[self.child.pk,'result',result.pk])
        self.client.force_login(self.teacher)
        self.client.get(url)
        result.refresh_from_db();self.assertFalse(result.withdrawn)
        self.client.post(url,{'withdrawn':'1'})
        self.client.force_login(self.parent)
        self.assertNotContains(self.client.get(reverse('student_dossier',args=[self.child.pk])),'Toets breuken')
        self.assertEqual(self.client.get(reverse('dossier_file_download',args=[file.pk])).status_code,404)
        self.assertEqual(DossierFile.objects.count(),1)
        self.client.force_login(self.teacher);self.client.post(url,{'withdrawn':'0'})
        self.client.force_login(self.parent)
        response=self.client.get(reverse('dossier_file_download',args=[file.pk]));self.assertEqual(response.status_code,200)
        b''.join(response.streaming_content)

    def test_file_withdrawal_is_idempotent_and_hides_photo_route(self):
        file=self.file()
        self.client.force_login(self.teacher)
        url=reverse('dossier_visibility',args=[self.child.pk,'file',file.pk])
        for _ in range(2):self.client.post(url,{'withdrawn':'1'})
        self.client.force_login(self.parent)
        self.assertEqual(self.client.get(reverse('dossier_file_download',args=[file.pk])).status_code,404)

    def test_class_results_preview_then_scoped_atomic_publish(self):
        self.client.force_login(self.teacher)
        url=reverse('class_results',args=[self.group.pk])
        response=self.client.post(url,self.class_data())
        self.assertContains(response,'Controleer resultaten')
        self.assertFalse(StudentResult.objects.exists())
        token=self.client.session[f'pending_class_results_{self.group.pk}']['token']
        self.client.post(url,{'action':'apply','token':token})
        self.assertEqual(StudentResult.objects.count(),2)
        self.client.post(url,{'action':'apply','token':token})
        self.assertEqual(StudentResult.objects.count(),2)
        self.client.force_login(self.peer)
        self.assertNotContains(self.client.get(reverse('student_dossier',args=[self.peer_child.pk])),'Dictee')

    def test_class_results_reject_other_group_duplicate_and_empty_rows(self):
        self.client.force_login(self.teacher)
        url=reverse('class_results',args=[self.group.pk])
        for data in [self.class_data(**{'pupils-0-student':self.foreign_child.pk}),
                     self.class_data(**{'pupils-0-student':self.other_child.pk}),
                     self.class_data(**{'pupils-1-student':self.child.pk}),
                     self.class_data(**{'pupils-0-value':'','pupils-1-value':'','pupils-0-note':''})]:
            self.assertEqual(self.client.post(url,data).status_code,200)
            self.assertNotIn(f'pending_class_results_{self.group.pk}',self.client.session)
        self.assertFalse(StudentResult.objects.exists())

    def test_class_results_apply_rechecks_group_membership_before_any_writes(self):
        self.client.force_login(self.teacher)
        url=reverse('class_results',args=[self.group.pk])
        self.client.post(url,self.class_data())
        token=self.client.session[f'pending_class_results_{self.group.pk}']['token']
        self.child2.groep=self.other_group;self.child2.save()
        self.client.post(url,{'action':'apply','token':token})
        self.assertFalse(StudentResult.objects.exists())

    def test_group_scope_and_visibility_forms_require_authentication(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('class_results',args=[self.foreign_group.pk])).status_code,404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('student_dossier',args=[self.child.pk])).status_code,302)

    def test_result_text_is_escaped_and_parent_navigation_links_to_dossier(self):
        StudentResult.objects.create(student=self.child,subject='Taal',title='<script>bad()</script>',value='<b>8</b>')
        response=self.client.get(reverse('student_dossier',args=[self.child.pk]))
        self.assertNotContains(response,'<script>bad()</script>')
        self.assertContains(response,'&lt;b&gt;8&lt;/b&gt;')
        self.assertContains(self.client.get(reverse('parent_portal')),reverse('student_dossier',args=[self.child.pk]))
