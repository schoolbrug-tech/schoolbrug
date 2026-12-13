from django.test import TestCase
from django.urls import reverse
from accounts import test_regressions as regression
from accounts.models import AppUser, LearningGroup
from students.models import Student, StudentGuardian


class ProfileContactTests(TestCase):
    setUp = regression.BoundaryTests.setUp

    def authorize(self):
        self.teacher.portal_permissions += ['manage_pupils','manage_contacts']
        self.teacher.save()
        self.client.force_login(self.teacher)

    def data(self, **changes):
        return dict(voornaam='Alex', achternaam='Voorbeeld', email='new@example.invalid',
                    adres='Voorbeeldstraat 1', postcode='1234 AB', plaats='Teststad',
                    telefoon='0612345678', **changes)

    def test_parent_cannot_edit_child_or_other_contact_even_directly(self):
        for route,args in [('edit_student_photo',[self.child.pk]),
                           ('edit_student_details',[self.child.pk]),
                           ('edit_guardian_contact',[self.child.pk,self.parent.pk])]:
            for response in (self.client.get(reverse(route,args=args)),self.client.post(reverse(route,args=args),{})):
                self.assertEqual(response.status_code,403)
        response=self.client.get(reverse('student_profile',args=[self.child.pk]))
        self.assertNotContains(response,'Profielfoto wijzigen')
        self.assertEqual(response['Cache-Control'],'private, no-store')

    def test_contact_right_is_opt_in(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse('edit_guardian_contact',args=[self.child.pk,self.parent.pk]),self.data()).status_code,403)

    def test_teacher_contact_edit_keeps_email_role_and_password(self):
        self.authorize()
        self.parent.email='old@example.invalid'; self.parent.save()
        old_password=self.parent.password
        data=self.data(); data.update(role='beheerder',is_superuser='on',password='changed')
        response=self.client.post(reverse('edit_guardian_contact',args=[self.child.pk,self.parent.pk]),data)
        self.assertEqual(response.status_code,302)
        self.parent.refresh_from_db()
        self.assertEqual(self.parent.email,'old@example.invalid')
        self.assertEqual(self.parent.adres,'Voorbeeldstraat 1')
        self.assertEqual(self.parent.role,'verzorger')
        self.assertEqual(self.parent.password,old_password)
        self.assertFalse(self.parent.is_superuser)

    def test_edit_cannot_escape_group_school_or_child_link(self):
        self.authorize()
        othergroup=LearningGroup.objects.create(school=self.school,naam='Geen eigen groep')
        child=Student.objects.create(school=self.school,groep=othergroup,voornaam='AndereGroep')
        StudentGuardian.objects.create(student=child,guardian=self.parent)
        unrelated=AppUser.objects.create_user(username='unrelated',school=self.school,role='ouder')
        for student,guardian in [(self.foreign_child,self.parent),(child,self.parent),(self.child,unrelated)]:
            self.assertEqual(self.client.post(reverse('edit_guardian_contact',args=[student.pk,guardian.pk]),self.data()).status_code,404)

    def test_admin_email_edit_and_duplicate_rejected(self):
        self.teacher.role='beheerder'; self.teacher.save(); self.client.force_login(self.teacher)
        url=reverse('edit_guardian_contact',args=[self.child.pk,self.parent.pk])
        self.assertEqual(self.client.post(url,self.data()).status_code,302)
        self.parent.refresh_from_db(); self.assertEqual(self.parent.email,'new@example.invalid')
        AppUser.objects.create_user(username='duplicate',school=self.school,email='duplicate@example.invalid')
        data=self.data(); data['email']='DUPLICATE@example.invalid'
        self.assertContains(self.client.post(url,data),'al aan een ander account gekoppeld')
        self.school.login_email_code_required=True; self.school.save()
        # Form must disable the login address when mandatory email verification is enabled.
        from django.test import RequestFactory
        from students.views import edit_guardian_contact
        request=RequestFactory().get(url); request.user=self.teacher
        response=edit_guardian_contact(request,self.child.pk,self.parent.pk)
        self.assertContains(response,'name="email"',html=False)
        self.assertContains(response,'disabled',html=False)

    def test_parent_never_sees_other_guardian_private_contact(self):
        other=AppUser.objects.create_user(username='second',school=self.school,role='ouder',adres='GEHEIM ADRES')
        StudentGuardian.objects.create(student=self.child,guardian=other)
        self.assertNotContains(self.client.get(reverse('student_profile',args=[self.child.pk])),'GEHEIM ADRES')

    def test_medical_details_are_not_on_general_profiles(self):
        self.child.medische_info={'diagnose':'GEHEIM MEDISCH'};self.child.save()
        self.authorize()
        self.teacher.role='beheerder';self.teacher.save()
        for route,args in [('student_profile',[self.child.pk]),('pupils',[])]:
            response=self.client.get(reverse(route,args=args))
            self.assertNotContains(response,'GEHEIM MEDISCH')
            self.assertNotContains(response,'Medische informatie:')

    def test_child_basic_edit_and_leiding_cannot_change_photo(self):
        self.authorize()
        response=self.client.post(reverse('edit_student_details',args=[self.child.pk]),{
            'voornaam':'Nieuw','achternaam':'Kind','geboortedatum':'2018-01-02','leerlingnummer':'TEST'})
        self.assertEqual(response.status_code,302)
        self.child.refresh_from_db();self.assertEqual(self.child.voornaam,'Nieuw')
        self.teacher.role='leiding';self.teacher.save()
        self.assertEqual(self.client.get(reverse('edit_student_photo',args=[self.child.pk])).status_code,403)

    def test_alphabet_matches_stored_surname_and_preserves_boundaries(self):
        self.authorize()
        self.child.achternaam='Brouwer';self.child.save()
        self.child2.achternaam='Évers';self.child2.save()
        url=reverse('group_feed',args=[self.group.pk])
        response=self.client.get(url,{'letter':'b'})
        self.assertEqual([p.pk for p in response.context['pupils']],[self.child.pk])
        self.assertEqual(response.context['selected_letter'],'B')
        self.assertEqual([p.pk for p in self.client.get(url,{'letter':'E'}).context['pupils']],[self.child2.pk])
        self.assertEqual(len(self.client.get(url,{'letter':'<script>'}).context['pupils']),2)
        self.client.force_login(self.parent)
        self.assertNotContains(self.client.get(url,{'letter':'B'}),'Leerlingen filteren op achternaam')
