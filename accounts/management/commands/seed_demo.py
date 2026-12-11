"""Seed-script: testdata voor de demo aan de school.

Gebruik:
    python manage.py seed_demo

Maakt: 1 school, 1 schooljaar, 4 groepen, 100 leerlingen,
50 ouderaccounts, 10 leerkrachten, plus voorbeeldberichten,
absenties, activiteiten, vrijwilligersvragen en gesprekstijdvakken.
"""
import random
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import School, SchoolYear, LearningGroup, AppUser, UserRoleAssignment
from students.models import Student, StudentGuardian, PrivacyPreference
from absences.models import Absence
from communication.models import MessageThread, Message, MessageRecipient
from activities.models import Activity, ActivitySignup, VolunteerRequest, VolunteerResponse
from conversations.models import ConversationSlot, ConversationBooking


VOORNAMEN = ['Emma', 'Noah', 'Olivia', 'Liam', 'Sophie', 'Lucas', 'Mila', 'Daan',
             'Tess', 'Sem', 'Fenna', 'Lucas', 'Sarah', 'Bo', 'Yara', 'Nina',
             'Milan', 'Sara', 'Thijs', 'Lotte', 'Finn', 'Evi', 'Jesse', 'Sanne',
             'Max', 'Julia', 'Stijn', 'Anna', 'Tom', 'Lisa', 'Ruben', 'Eva',
             'Joris', 'Femke', 'Sven', 'Maud', 'Koen', 'Noor', 'Bram', 'Lieve']
ACHTERNAMEN = ['Jansen', 'De Vries', 'Van den Berg', 'Van Dijk', 'Bakker',
               'Janssen', 'Visser', 'Smit', 'Meijer', 'De Boer', 'Mulder',
               'Groot', 'Koops', 'Willems', 'Dijkstra', 'Prins', 'Bloem',
               'Kuipers', 'Vos', 'Peters', 'Hermans', 'Lensen', 'Dekker',
               'Brouwer', 'Van Leeuwen', 'Reinders', 'Vink', 'Aarts',
               'Verschuur', 'Dijksma', 'Nijkamp', 'Postma', 'Sikkema',
               'Temel', 'Vegter', 'Wierda', 'Zijlstra', 'Aalders', 'Bosman']


class Command(BaseCommand):
    help = 'Vult de database met realistische testdata voor de schooldemo.'

    def add_arguments(self, parser):
        parser.add_argument('--wachtwoord', default='Welkom123',
                            help='Wachtwoord voor alle testaccounts (default: Welkom123)')

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Demo-accounts zijn alleen toegestaan met DJANGO_DEBUG=1 in een lege testomgeving.')
        random.seed(42)  # reproducibel
        wachtwoord = options['wachtwoord']

        # --- School ---
        school, _ = School.objects.get_or_create(
            naam='De Regenboog School',
            defaults={'email_domein': 'regenboog.nl',
                      'adres': 'Schoolstraat 10, Deventer'})
        jaar, _ = SchoolYear.objects.get_or_create(
            school=school, label='2026-2027',
            defaults={'start_date': date(2026, 8, 17),
                      'end_date': date(2027, 7, 31)})

        groepen = []
        for naam in ['Groep 3A', 'Groep 4A', 'Groep 5A', 'Groep 6A']:
            g, _ = LearningGroup.objects.get_or_create(
                school=school, naam=naam, defaults={'schoolyear': jaar})
            groepen.append(g)

        # --- Beheerder + leiding ---
        beheerder, beheerder_new = AppUser.objects.get_or_create(
            school=school, username='beheerder',
            defaults={'role': AppUser.ROLE_BEHEERDER,
                      'voornaam': 'Sanne', 'achternaam': 'Kool',
                      'email': 'beheerder@regenboog.nl',
                      'is_staff': True, 'is_superuser': True})
        if beheerder_new:
            beheerder.set_password(wachtwoord)
            beheerder.save()

        leiding, leiding_new = AppUser.objects.get_or_create(
            school=school, username='leiding',
            defaults={'role': AppUser.ROLE_LEIDING,
                      'voornaam': 'Marieke', 'achternaam': 'Hoekstra',
                      'email': 'leiding@regenboog.nl', 'is_staff': True})
        if leiding_new:
            leiding.set_password(wachtwoord)
            leiding.save()

        # --- Leerkrachten (1 per groep + 1 extra mentor) ---
        leerkrachten = []
        for i, g in enumerate(groepen):
            u, user_new = AppUser.objects.get_or_create(
                school=school, username=f'leerkracht{i+1}',
                defaults={'role': AppUser.ROLE_MENTOR,
                          'voornaam': VOORNAMEN[i],
                          'achternaam': ACHTERNAMEN[i],
                          'email': f'leerkracht{i+1}@regenboog.nl'})
            if user_new:
                u.set_password(wachtwoord)
                u.save()
            UserRoleAssignment.objects.get_or_create(user=u, group=g, role='mentor')
            leerkrachten.append(u)

        # --- Ouders (50) ---
        ouders = []
        for i in range(50):
            v, a = VOORNAMEN[i % len(VOORNAMEN)], ACHTERNAMEN[i % len(ACHTERNAMEN)]
            username = f'ouder{i+1}'
            u, user_new = AppUser.objects.get_or_create(
                school=school, username=username,
                defaults={'role': AppUser.ROLE_OUDER,
                          'voornaam': v, 'achternaam': a,
                          'email': f'{username}@regenboog.nl',
                          'taalpref': random.choice(['nl', 'nl', 'nl', 'en', 'tr'])})
            if user_new:
                u.set_password(wachtwoord)
                u.save()
            ouders.append(u)

        # --- Leerlingen (100) + ouderkoppeling + privacy ---
        leerlingen = []
        for i in range(100):
            g = groepen[i % 4]
            v, a = VOORNAMEN[i % len(VOORNAMEN)], ACHTERNAMEN[(i * 7) % len(ACHTERNAMEN)]
            s, _ = Student.objects.get_or_create(
                school=school, groep=g, voornaam=v, achternaam=a,
                defaults={'schoolyear': jaar,
                          'leerlingnummer': f'S{1000+i}',
                          'geboortedatum': date(2020 - (i % 4), (i % 12) + 1, (i % 28) + 1)})
            PrivacyPreference.objects.get_or_create(student=s)
            # Koppel 1-2 ouders per kind
            ouder_indices = random.sample(range(50), 2)
            for oi in ouder_indices:
                StudentGuardian.objects.get_or_create(
                    student=s, guardian=ouders[oi],
                    defaults={'is_primary': oi == ouder_indices[0]})
            leerlingen.append(s)

        # --- Voorbeeldberichten ---
        thread, _ = MessageThread.objects.get_or_create(
            school=school, kind='mededeling', groep=groepen[3],
            created_by=leiding,
            defaults={'title': 'Welkom op SchoolBrug!'})
        msg, _ = Message.objects.get_or_create(
            thread=thread, sender=leiding,
            defaults={'body': 'Beste ouders, welkom bij onze nieuwe ouderomgeving. '
                              'Meld u aan, bekijk de activiteiten en plan uw oudergesprekken.'})
        for o in AppUser.objects.filter(kinderen__student__groep=groepen[3]).distinct():
            MessageRecipient.objects.get_or_create(thread=thread, user=o)

        thread2, _ = MessageThread.objects.get_or_create(
            school=school, kind='bericht', student=leerlingen[0],
            created_by=leerkrachten[3],
            defaults={'title': 'Bericht over Emma Jansen'})
        Message.objects.get_or_create(
            thread=thread2, sender=ouders[0],
            defaults={'body': 'Beste juf, Emma is vanmiddag wat moe. '
                              'Kan zij vroeg naar huis?'})

        for participant in [ouders[0], leerkrachten[3]]:
            MessageRecipient.objects.get_or_create(thread=thread2, user=participant)

        # --- Absenties (verspreid over laatste 2 weken) ---
        vandaag = timezone.localdate()
        for s in random.sample(leerlingen, 15):
            d = vandaag - timedelta(days=random.randint(0, 14))
            Absence.objects.get_or_create(
                student=s, datum=d,
                defaults={'type': random.choice(['ziek', 'anders', 'te_laat']),
                          'eind_datum': d,
                          'eind_datum': d,
                          'reden': 'Op ouderverzoek gemeld via de app.',
                          'gemeld_door': random.choice(ouders),
                          'status': 'gemeld'})

        # --- Activiteit + vrijwilligers ---
        activiteit, _ = Activity.objects.get_or_create(
            school=school, groep=groepen[2], titel='Klassenuitje Pretpark',
            defaults={'beschrijving': 'Bezoek aan Pretpark de Veluwerand.',
                      'locatie': 'Pretpark Deventer',
                      'start_tijd': timezone.now() + timedelta(days=30),
                      'capaciteit': 25, 'created_by': leerkrachten[2]})
        voorbeelden = [s for s in leerlingen if s.groep_id == groepen[2].id][:8]
        for s in voorbeelden:
            ActivitySignup.objects.get_or_create(activity=activiteit, student=s,
                                                defaults={'ouders': random.choice(ouders)})
        vr, _ = VolunteerRequest.objects.get_or_create(
            activity=activiteit, need_type='vervoer',
            defaults={'omschrijving': 'Busvervoer nodig voor 25 kinderen.', 'aantal': 1})
        for o in random.sample(ouders, 4):
            VolunteerResponse.objects.get_or_create(request=vr, ouder=o,
                                                   defaults={'toezegging': 'ja'})

        # --- Gesprekstijdvakken + boekingen ---
        dag = vandaag + timedelta(days=10)
        for slot_nr, (start, eind) in enumerate([(time(15, 30), time(16, 0)),
                                                (time(16, 0), time(16, 30)),
                                                (time(16, 30), time(17, 0))]):
            slot, _ = ConversationSlot.objects.get_or_create(
                groep=groepen[3], datum=dag, start_tijd=start, eind_tijd=eind,
                mentor=leerkrachten[3])
            for s in [s for s in leerlingen if s.groep_id == groepen[3].id][slot_nr:slot_nr+1]:
                ouder = StudentGuardian.objects.filter(student=s).first()
                if ouder:
                    ConversationBooking.objects.get_or_create(slot=slot, student=s,
                                                              defaults={'ouder': ouder.guardian})

        self.stdout.write(self.style.SUCCESS('Seed voltooid:'))
        self.stdout.write(f'  School: {school.naam} ({jaar.label})')
        self.stdout.write(f'  Groepen: {len(groepen)}, Leerlingen: {len(leerlingen)}')
        self.stdout.write(f'  Ouders: {len(ouders)}, Leerkrachten: {len(leerkrachten)}')
        self.stdout.write(f'  Inloggen: beheerder / {wachtwoord} (of ouder1..ouder50)')
