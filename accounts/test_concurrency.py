from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from unittest import skipUnless
from django.db import connection, close_old_connections
from django.test import TransactionTestCase, Client
from django.urls import reverse
from django.utils import timezone
from accounts.models import School, LearningGroup, AppUser
from students.models import Student, StudentGuardian
from activities.models import Activity, ActivitySignup
from conversations.models import ConversationSlot, ConversationBooking

@skipUnless(connection.vendor == 'postgresql', 'Concurrent writes require the production PostgreSQL database')
class ConcurrentBookingTests(TransactionTestCase):
    def setUp(self):
        school=School.objects.create(naam='Concurrency')
        group=LearningGroup.objects.create(school=school,naam='A')
        self.teacher=AppUser.objects.create(username='t',school=school,role='mentor')
        self.parents=[]
        self.children=[]
        for number in range(2):
            parent=AppUser.objects.create(username=f'p{number}',school=school)
            child=Student.objects.create(school=school,groep=group,voornaam=str(number))
            StudentGuardian.objects.create(student=child,guardian=parent)
            self.parents.append(parent)
            self.children.append(child)
        self.activity=Activity.objects.create(school=school,groep=group,titel='Capaciteit 1',capaciteit=1,start_tijd=timezone.now())
        self.slot=ConversationSlot.objects.create(groep=group,mentor=self.teacher,datum=timezone.localdate()+timedelta(days=1),start_tijd=time(15),eind_tijd=time(15,10))

    def compete(self,route,object_id):
        from threading import Barrier
        barrier=Barrier(2)
        def attempt(number):
            close_old_connections()
            try:
                client=Client()
                client.force_login(self.parents[number])
                barrier.wait(timeout=10)
                return client.post(reverse(route,args=[object_id,self.children[number].pk])).status_code
            finally: close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses=list(pool.map(attempt,range(2)))
        self.assertEqual(responses,[302,302])

    def test_activity_capacity_with_simultaneous_signups(self):
        self.compete('activity_aanmelden',self.activity.pk)
        self.assertEqual(ActivitySignup.objects.count(),1)

    def test_slot_with_simultaneous_bookings(self):
        self.compete('gesprek_boeken',self.slot.pk)
        self.assertEqual(ConversationBooking.objects.exclude(status='geannuleerd').count(),1)
