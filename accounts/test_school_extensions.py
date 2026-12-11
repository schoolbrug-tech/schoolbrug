import io
from tempfile import TemporaryDirectory
from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse
from PIL import Image
from openpyxl import Workbook
from accounts import test_regressions as regression
from accounts.models import AppUser, LearningGroup, UserRoleAssignment
from accounts.admin_forms import PortalUserChangeForm
from students.models import Student, StudentGuardian
from students.importing import parse_roster, apply_roster
from communication.models import MessageThread, MessageRecipient, ClassParentChat, MediaFile
from agenda.models import AgendaItem
from agenda.importing import parse_calendar, apply_calendar


def roster(name='test.csv'):
    return SimpleUploadedFile(name,b'leerlingnummer;voornaam;achternaam;groep;ouder_email\n001;Ada;Test;Nieuw;ada@example.org\n')


def calendar(title='Sportdag', extra=''):
    data=f'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:school-1\r\nSUMMARY:{title}\r\nDTSTART;VALUE=DATE:20270501\r\nDTEND;VALUE=DATE:20270502\r\nLOCATION:Sportveld\r\n{extra}END:VEVENT\r\nEND:VCALENDAR\r\n'
    return SimpleUploadedFile('school.ics',data.encode())


def photo():
    file=io.BytesIO()
    image=Image.new('RGB',(800,600),'red')
    exif=Image.Exif();exif[270]='Remove private metadata'
    image.save(file,format='JPEG',exif=exif)
    return SimpleUploadedFile('foto.jpg',file.getvalue(),content_type='image/jpeg')


class SchoolExtensionsTests(TestCase):
    def setUp(self):
        regression.BoundaryTests.setUp(self)
        from accounts.models import SchoolYear
        from django.utils import timezone
        from datetime import timedelta
        year=SchoolYear.objects.create(school=self.school,label='Huidig',start_date=timezone.localdate()-timedelta(days=30),end_date=timezone.localdate()+timedelta(days=30))
        self.group.schoolyear=year;self.group.save()

    def login_admin(self):
        admin=AppUser.objects.create_user(username='beheer',role='beheerder',school=self.school)
        self.client.force_login(admin)
        return admin

    def test_disabled_capabilities_block_routes_even_with_group_assignment(self):
        self.teacher.portal_permissions=[];self.teacher.save()
        self.client.force_login(self.teacher)
        routes=[('opstellen',[]),('pupils',[]),('dagoverzicht',[]),('import_calendar',[]),
                ('planning_create',['agenda']),('planning_create',['activiteit']),('planning_create',['tijdvak']),
                ('planning_create',['document']),('edit_student_photo',[self.child.pk])]
        for name,args in routes:
            with self.subTest(route=name,args=args):
                self.assertEqual(self.client.get(reverse(name,args=args)).status_code,403)
        self.assertEqual(self.client.get(reverse('staff_portal')).status_code,200)
        self.assertNotContains(self.client.get(reverse('staff_portal')),'Absenties beheren')

    def test_admin_form_uses_rights_checkboxes(self):
        form=PortalUserChangeForm(instance=self.teacher)
        self.assertIn('manage_agenda',dict(form.fields['portal_permissions'].choices))
        self.assertNotIn('view_medical',form.initial['portal_permissions'])

    def test_child_target_message_reaches_only_child_guardians(self):
        self.client.force_login(self.teacher)
        response=self.client.post(reverse('opstellen'),{'title':'Kindbericht','kind':'bericht','student':self.child.pk,'body':'Hallo'})
        self.assertEqual(response.status_code,302)
        thread=MessageThread.objects.get(title='Kindbericht')
        self.assertEqual(thread.student,self.child)
        self.assertEqual(set(thread.ontvangers.values_list('user_id',flat=True)),{self.parent.pk,self.teacher.pk})

    def test_child_target_rejects_foreign_child(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse('opstellen'),{'title':'Lek','kind':'bericht','student':self.foreign_child.pk,'body':'Hallo'})
        self.assertFalse(MessageThread.objects.filter(title='Lek').exists())

    def test_parent_chat_opt_in_teacher_exclusion_and_leave(self):
        self.group.parent_chat_mode='parents_only';self.group.save()
        response=self.client.post(reverse('open_parent_chat',args=[self.group.pk]))
        self.assertEqual(response.status_code,302)
        chat=ClassParentChat.objects.get(group=self.group)
        self.assertContains(self.client.get(reverse('thread_detail',args=[chat.thread_id])),'Ouderchat')
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse('open_parent_chat',args=[self.group.pk])).status_code,403)
        MessageRecipient.objects.create(thread=chat.thread,user=self.teacher)
        self.assertEqual(self.client.get(reverse('thread_detail',args=[chat.thread_id])).status_code,404)
        self.client.force_login(self.parent)
        self.client.post(reverse('leave_parent_chat',args=[chat.pk]))
        self.assertEqual(self.client.get(reverse('thread_detail',args=[chat.thread_id])).status_code,404)

    def test_parent_chat_removed_parent_loses_access_and_mode_switch_hides_history(self):
        self.group.parent_chat_mode='parents_only';self.group.save()
        self.client.post(reverse('open_parent_chat',args=[self.group.pk]))
        chat=ClassParentChat.objects.get(group=self.group)
        self.group.parent_chat_mode='with_teachers';self.group.save()
        self.assertEqual(self.client.get(reverse('thread_detail',args=[chat.thread_id])).status_code,404)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse('open_parent_chat',args=[self.group.pk])).status_code,403)
        self.group.parent_chat_mode='parents_only';self.group.save()
        self.client.force_login(self.parent)
        self.client.post(reverse('open_parent_chat',args=[self.group.pk]))
        new=ClassParentChat.objects.get(group=self.group,mode='parents_only')
        StudentGuardian.objects.filter(guardian=self.parent).delete()
        self.assertEqual(self.client.get(reverse('thread_detail',args=[new.thread_id])).status_code,404)

    def test_csv_import_preview_does_not_mutate_then_apply_is_idempotent(self):
        self.login_admin()
        response=self.client.post(reverse('import_roster'),{'file':roster(),'create_groups':'on'})
        self.assertContains(response,'Import controleren')
        self.assertFalse(Student.objects.filter(leerlingnummer='001').exists())
        token=self.client.session['pending_roster_import']['token']
        self.assertEqual(self.client.post(reverse('import_roster'),{'action':'apply','token':'wrong'}).status_code,302)
        self.assertFalse(Student.objects.filter(leerlingnummer='001').exists())
        self.client.post(reverse('import_roster'),{'action':'apply','token':token})
        pupil=Student.objects.get(leerlingnummer='001')
        parent=pupil.verzorgers.get().guardian
        self.assertFalse(parent.has_usable_password())
        apply_roster(self.school,parse_roster(roster()),True)
        self.assertEqual(Student.objects.filter(leerlingnummer='001').count(),1)

    def test_excel_parser_and_group_creation_are_explicit(self):
        book=Workbook();sheet=book.active
        sheet.append(['voornaam','achternaam','klas','ouder_email'])
        sheet.append(['Els','Voorbeeld','Nieuw','els@example.org'])
        content=io.BytesIO();book.save(content)
        rows=parse_roster(SimpleUploadedFile('klas.xlsx',content.getvalue()))
        with self.assertRaises(ValueError): apply_roster(self.school,rows)
        counts=apply_roster(self.school,rows,True)
        self.assertEqual(counts['groups_created'],1)

    def test_invalid_import_is_atomic_and_teacher_cannot_import(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('import_roster')).status_code,403)
        rows=parse_roster(roster());rows[0]['ouder_email']='invalid'
        with self.assertRaises(ValueError):apply_roster(self.school,rows,True)
        self.assertFalse(LearningGroup.objects.filter(naam='Nieuw').exists())

    def test_profile_and_photo_are_private_and_sanitized(self):
        with TemporaryDirectory() as directory,override_settings(MEDIA_ROOT=directory):
            self.child.photo=photo();self.child.save()
            with Image.open(self.child.photo.path) as image:
                self.assertLessEqual(max(image.size),512)
                self.assertFalse(image.getexif())
            self.assertContains(self.client.get(reverse('student_profile',args=[self.child.pk])),'EigenKind')
            response=self.client.get(reverse('student_photo',args=[self.child.pk]))
            self.assertEqual(response.status_code,200)
            self.assertTrue(b''.join(response.streaming_content).startswith(b'\xff\xd8'))
            self.assertEqual(self.client.get(reverse('student_profile',args=[self.foreign_child.pk])).status_code,404)
            self.client.force_login(self.teacher)
            self.assertEqual(self.client.get(reverse('edit_student_photo',args=[self.child.pk])).status_code,403)
            self.teacher.portal_permissions += ['manage_pupils'];self.teacher.save()
            self.assertEqual(self.client.get(reverse('edit_student_photo',args=[self.child.pk])).status_code,200)

    def test_forged_photo_is_rejected(self):
        from accounts.files import validate_upload
        with self.assertRaises(ValidationError):validate_upload(SimpleUploadedFile('fake.jpg',b'\xff\xd8\xffnot-an-image'))

    def test_media_requires_human_audience_check_and_strips_exif(self):
        self.client.force_login(self.teacher)
        with TemporaryDirectory() as directory,override_settings(MEDIA_ROOT=directory):
            data={'title':'Fotos','kind':'mededeling','group':self.group.pk,'body':'Vandaag','file':photo()}
            self.client.post(reverse('opstellen'),data)
            self.assertFalse(MessageThread.objects.filter(title='Fotos').exists())
            data['file']=photo();data['media_checked']='on'
            self.assertEqual(self.client.post(reverse('opstellen'),data).status_code,302)
            media=MediaFile.objects.get()
            with Image.open(media.file.path) as image:self.assertFalse(image.getexif())

    def test_calendar_preview_then_apply_updates_without_duplicates(self):
        self.client.force_login(self.teacher)
        response=self.client.post(reverse('import_calendar'),{'file':calendar(),'source_name':'Lesagenda','group':self.group.pk})
        self.assertContains(response,'Agenda controleren')
        self.assertFalse(AgendaItem.objects.filter(external_uid='school-1').exists())
        token=self.client.session['pending_calendar_import']['token']
        self.client.post(reverse('import_calendar'),{'action':'apply','token':token})
        item=AgendaItem.objects.get(external_uid='school-1');self.assertTrue(item.all_day)
        self.assertEqual(apply_calendar(self.teacher,self.group,'Lesagenda',parse_calendar(calendar()))['unchanged'],1)
        self.assertEqual(apply_calendar(self.teacher,self.group,'Lesagenda',parse_calendar(calendar('Nieuwe titel')))['updated'],1)
        self.assertEqual(AgendaItem.objects.filter(external_uid='school-1').count(),1)

    def test_calendar_rejects_recurrence_foreign_group_and_schoolwide_teacher(self):
        with self.assertRaises(ValueError):parse_calendar(calendar(extra='RRULE:FREQ=DAILY\r\n'))
        self.client.force_login(self.teacher)
        for group in ('',self.foreign_group.pk):
            self.client.post(reverse('import_calendar'),{'file':calendar(),'source_name':'Les','group':group})
        self.assertNotIn('pending_calendar_import',self.client.session)

    def test_calendar_permission_revoked_between_preview_and_apply(self):
        self.client.force_login(self.teacher)
        self.client.post(reverse('import_calendar'),{'file':calendar(),'source_name':'Les','group':self.group.pk})
        token=self.client.session['pending_calendar_import']['token']
        self.teacher.portal_permissions=[];self.teacher.save()
        self.assertEqual(self.client.post(reverse('import_calendar'),{'action':'apply','token':token}).status_code,403)
        self.assertFalse(AgendaItem.objects.filter(external_uid='school-1').exists())

    def test_activation_link_allows_unusable_password_account(self):
        self.parent.set_unusable_password();self.parent.save()
        output=io.StringIO();call_command('maak_activatielink',username=self.parent.username,base_url='https://school.example',stdout=output)
        from urllib.parse import urlparse
        path=urlparse(output.getvalue().strip()).path
        self.client.logout()
        response=self.client.get(path)
        response=self.client.post(response.url,{'new_password1':'A-new-long-password2027!','new_password2':'A-new-long-password2027!'})
        self.assertEqual(response.status_code,302)
        self.parent.refresh_from_db();self.assertTrue(self.parent.has_usable_password())
