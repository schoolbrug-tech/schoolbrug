from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase,override_settings
from django.urls import reverse
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser
from students.models import StudentGuardian
from communication.models import SchoolForm,FormQuestion,FormSubmission,MessageRecipient
from communication.followup import remind
from communication.push import dispatch
from communication.questionnaires import publish,submit,AnswerForm


class QuestionnaireTests(TestCase):
    setUp=regression.BoundaryTests.setUp

    def create_data(self,kind='poll'):
        return {'kind':kind,'title':'Uitstapje','description':'Wat heeft je voorkeur?','group':self.group.pk,
            'closes_at':(timezone.localtime()+timedelta(days=7)).strftime('%Y-%m-%dT%H:%M'),'checked':'on',
            'questions-TOTAL_FORMS':'1','questions-INITIAL_FORMS':'0','questions-MIN_NUM_FORMS':'1','questions-MAX_NUM_FORMS':'20',
            'questions-0-prompt':'Welke dag?','questions-0-kind':'single','questions-0-required':'on','questions-0-options':'Maandag\nDinsdag'}

    def published(self):
        return publish(self.teacher,{'kind':'poll','title':'Uitstapje','description':'Kies een dag','group':self.group,'closes_at':timezone.now()+timedelta(days=1)},
            [{'prompt':'Welke dag?','kind':'single','required':True,'options':['Maandag','Dinsdag']}])

    def answer_data(self,questionnaire,value='0'):
        return {f'q_{questionnaire.questions.get().pk}':value}

    def test_staff_creates_poll_and_parents_receive_scoped_thread(self):
        self.client.force_login(self.teacher)
        response=self.client.post(reverse('questionnaire_create'),self.create_data())
        self.assertEqual(response.status_code,302)
        form=SchoolForm.objects.get()
        self.assertEqual(form.questions.count(),1)
        self.assertTrue(form.thread.ontvangers.filter(user=self.parent).exists())
        self.assertContains(self.client.get(reverse('questionnaire_results',args=[form.pk])),'0 van 1')
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(reverse('thread_detail',args=[form.thread_id])),'Mijn antwoord bekijken / invullen')

    def test_parent_cannot_create_poll_and_teacher_cannot_target_other_school(self):
        self.assertEqual(self.client.get(reverse('questionnaire_create')).status_code,403)
        self.client.force_login(self.teacher)
        for group in ('',self.foreign_group.pk):
            data=self.create_data();data['group']=group
            self.client.post(reverse('questionnaire_create'),data)
        self.assertFalse(SchoolForm.objects.exists())

    def test_bad_question_options_deadline_and_too_many_questions_rejected(self):
        self.client.force_login(self.teacher)
        for field,value in [('questions-0-options','Zelfde\nZelfde'),('questions-0-options','Een'),
            ('closes_at','2000-01-01T10:00'),('questions-TOTAL_FORMS','1001')]:
            data=self.create_data();data[field]=value
            response=self.client.post(reverse('questionnaire_create'),data)
            self.assertEqual(response.status_code,200)
        self.assertFalse(SchoolForm.objects.exists())

    def test_poll_requires_one_choice_question(self):
        self.client.force_login(self.teacher)
        data=self.create_data();data['questions-0-kind']='text';data['questions-0-options']=''
        self.assertContains(self.client.post(reverse('questionnaire_create'),data),'Een poll heeft precies')
        self.assertFalse(SchoolForm.objects.exists())

    def test_response_saved_once_and_can_be_changed_until_deadline(self):
        form=self.published();url=reverse('questionnaire_answer',args=[form.pk])
        self.assertEqual(self.client.post(url,self.answer_data(form)).status_code,302)
        self.assertEqual(self.client.post(url,self.answer_data(form,'1')).status_code,302)
        self.assertEqual(form.submissions.count(),1)
        self.assertEqual(form.submissions.get().answers,self.answer_data(form,'1'))
        self.assertContains(self.client.get(url),'Je antwoord is opgeslagen')

    def test_forbidden_answer_choice_and_missing_required_answer_rejected(self):
        form=self.published();url=reverse('questionnaire_answer',args=[form.pk])
        for data in (self.answer_data(form,'999'),{}):
            self.client.post(url,data)
        self.assertFalse(form.submissions.exists())

    def test_parent_cannot_view_other_responses_or_export(self):
        form=self.published();submit(self.parent,form,self.answer_data(form))
        for name in ('questionnaire_results','questionnaire_export'):
            self.assertEqual(self.client.get(reverse(name,args=[form.pk])).status_code,403)
        outsider=AppUser.objects.create_user(username='foreign',school=self.other,role='ouder')
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(reverse('questionnaire_answer',args=[form.pk])).status_code,404)

    def test_unlinked_parent_cannot_answer_or_read_previous_response(self):
        form=self.published();submit(self.parent,form,self.answer_data(form))
        self.parent.kinderen.all().delete()
        self.assertEqual(self.client.get(reverse('questionnaire_answer',args=[form.pk])).status_code,404)

    def test_closed_and_expired_forms_preserve_previous_answers(self):
        form=self.published();submit(self.parent,form,self.answer_data(form))
        form.closes_at=timezone.now()-timedelta(seconds=1);form.save()
        self.client.post(reverse('questionnaire_answer',args=[form.pk]),self.answer_data(form,'1'))
        self.assertEqual(form.submissions.get().answers,self.answer_data(form))
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('questionnaire_close',args=[form.pk])).status_code,405)
        self.client.post(reverse('questionnaire_close',args=[form.pk]))
        form.refresh_from_db();self.assertTrue(form.closed)

    def test_form_supports_text_multiple_and_yesno_with_private_summary(self):
        form=publish(self.teacher,{'kind':'form','title':'Vragen','description':'Vul in','group':self.group,'closes_at':timezone.now()+timedelta(days=1)},[
            {'prompt':'Toelichting','kind':'text','required':False,'options':[]},
            {'prompt':'Dagen','kind':'multiple','required':True,'options':['Ma','Di']},
            {'prompt':'Kom je?','kind':'yesno','required':True,'options':[]}])
        questions=list(form.questions.all())
        data={f'q_{questions[0].pk}':'Eigen antwoord',f'q_{questions[1].pk}':['0','1'],f'q_{questions[2].pk}':'ja'}
        self.assertEqual(self.client.post(reverse('questionnaire_answer',args=[form.pk]),data).status_code,302)
        self.client.force_login(self.teacher)
        response=self.client.get(reverse('questionnaire_results',args=[form.pk]))
        self.assertContains(response,'Eigen antwoord');self.assertContains(response,'Ma: 1');self.assertContains(response,'Ja: 1')

    def test_each_guardian_has_separate_response(self):
        form=self.published()
        second=AppUser.objects.create_user(username='tweede',school=self.school,role='ouder')
        StudentGuardian.objects.create(student=self.child,guardian=second)
        MessageRecipient.objects.create(thread=form.thread,user=second)
        submit(self.parent,form,self.answer_data(form,'0'));submit(second,form,self.answer_data(form,'1'))
        self.assertEqual(form.submissions.count(),2)

    def test_csv_export_escapes_spreadsheet_formulas(self):
        form=self.published();question=form.questions.get();question.prompt='=SUM(A1)';question.options=['=HYPERLINK("bad")','Normaal'];question.save()
        submit(self.parent,form,self.answer_data(form))
        self.client.force_login(self.teacher)
        response=self.client.get(reverse('questionnaire_export',args=[form.pk]))
        self.assertContains(response,"'=SUM(A1)")
        self.assertIn("'=HYPERLINK",response.content.decode())
        self.assertEqual(response['Cache-Control'],'private, no-store')

    @override_settings(WEBPUSH_PRIVATE_KEY='test',WEBPUSH_SUBJECT='mailto:test@example.org')
    def test_form_reminder_skipped_if_parent_answers_before_delivery(self):
        form=self.published();reminder=remind(self.teacher,form.thread,'response')
        submit(self.parent,form,self.answer_data(form))
        with patch('communication.push.webpush') as send:dispatch()
        send.assert_not_called();self.assertIsNotNone(reminder.deliveries.get().sent_at)

    def test_form_reminder_targets_only_nonresponders_and_denies_revoked_right(self):
        form=self.published();submit(self.parent,form,self.answer_data(form))
        with self.assertRaises(ValueError):remind(self.teacher,form.thread,'response')
        self.teacher.portal_permissions=[];self.teacher.save();self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse('questionnaire_results',args=[form.pk])).status_code,403)
        self.assertEqual(self.client.post(reverse('message_reminder',args=[form.thread_id]),{'purpose':'response'}).status_code,403)
