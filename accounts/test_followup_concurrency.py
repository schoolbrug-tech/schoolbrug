from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest import skipUnless
from django.db import connection,close_old_connections
from django.test import TransactionTestCase
from django.utils import timezone
from accounts import test_regressions as regression
from accounts.models import AppUser
from communication.models import MessageThread,Message,MessageRecipient,MessageReminder
from communication.followup import remind
from communication.questionnaires import publish,submit


@skipUnless(connection.vendor=='postgresql','Requires production PostgreSQL row locks')
class FollowupConcurrencyTests(TransactionTestCase):
    setUp=regression.BoundaryTests.setUp

    def parallel(self,action):
        barrier=Barrier(2)
        def worker(number):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return action(number)
            finally:close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:return list(pool.map(worker,range(2)))

    def test_two_reminders_publish_only_one_batch(self):
        thread=MessageThread.objects.create(school=self.school,groep=self.group,created_by=self.teacher,kind='mededeling',requires_confirmation=True)
        Message.objects.create(thread=thread,sender=self.teacher,body='Hallo')
        MessageRecipient.objects.create(thread=thread,user=self.teacher)
        MessageRecipient.objects.create(thread=thread,user=self.parent)
        def action(number):
            try:
                remind(AppUser.objects.get(pk=self.teacher.pk),MessageThread.objects.get(pk=thread.pk),'confirmation')
                return 'created'
            except ValueError:return 'limited'
        self.assertCountEqual(self.parallel(action),['created','limited'])
        self.assertEqual(MessageReminder.objects.count(),1)
        self.assertEqual(thread.ontvangers.get(user=self.parent).reminder_count,1)

    def test_two_answer_updates_keep_one_submission(self):
        form=publish(self.teacher,{'kind':'poll','title':'Keuze','description':'Kies','group':self.group,'closes_at':timezone.now()+timedelta(days=1)},
            [{'prompt':'Welke?','kind':'single','required':True,'options':['A','B']}])
        question=form.questions.get()
        def action(number):
            submit(AppUser.objects.get(pk=self.parent.pk),form,{f'q_{question.pk}':str(number)})
            return 'saved'
        self.assertEqual(self.parallel(action),['saved','saved'])
        self.assertEqual(form.submissions.count(),1)
