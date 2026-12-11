from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class AnnualChatMigrationTests(TransactionTestCase):
    def test_existing_chat_is_preserved_closed_and_not_exposed_as_new_year(self):
        executor=MigrationExecutor(connection)
        final=executor.loader.graph.leaf_nodes()
        before=[('communication','0005_alter_messagethread_kind_classparentchat_and_more'),
                ('accounts','0005_school_login_email_code_required_and_more')]
        try:
            executor.migrate(before)
            apps=executor.loader.project_state(before).apps
            school=apps.get_model('accounts','School').objects.create(naam='Migratietest')
            group=apps.get_model('accounts','LearningGroup').objects.create(school=school,naam='Klas',parent_chat_mode='with_teachers')
            thread=apps.get_model('communication','MessageThread').objects.create(school=school,groep=group,kind='ouderchat',title='Historisch gesprek')
            chat=apps.get_model('communication','ClassParentChat').objects.create(group=group,mode='with_teachers',thread=thread)
            executor=MigrationExecutor(connection);executor.migrate(final)
            from communication.models import ClassParentChat,MessageThread
            from accounts.models import LearningGroup
            self.assertTrue(ClassParentChat.objects.get(pk=chat.pk).archived)
            self.assertTrue(MessageThread.objects.get(pk=thread.pk).closed)
            self.assertEqual(LearningGroup.objects.get(pk=group.pk).parent_chat_mode,'parents_only')
        finally:
            MigrationExecutor(connection).migrate(final)
