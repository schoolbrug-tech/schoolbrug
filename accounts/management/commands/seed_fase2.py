"""Seed fase-2-demo-data: agenda-items + portaal-documenten voor de schooldemo.

Gebruik:
    python manage.py seed_fase2
"""
from datetime import datetime, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import AppUser
from agenda.models import AgendaItem
from portal.models import Document
from students.models import StudentGuardian


class Command(BaseCommand):
    help = 'Vult agenda-items en portaal-documenten voor de demo.'

    def handle(self, *args, **options):
        beheerder = AppUser.objects.get(username='beheerder')
        school = beheerder.school
        groepen = list(school.groepen.all())
        if not groepen:
            self.stderr.write('Geen groepen gevonden; draai eerst seed_demo.')
            return

        vandaag = timezone.localdate()
        agenda_data = [
            (groepen[0], 'Start nieuwe week', 'Iedereen op school om 8:30.'),
            (groepen[1], 'Boekendag', 'Boeken ophalen bij de bibliotheek.'),
        ]
        for groep, titel, beschrijving in agenda_data:
            start = timezone.make_aware(datetime.combine(vandaag + timedelta(days=7), datetime.min.time()))
            AgendaItem.objects.get_or_create(
                school=school, groep=groep, title=titel,
                defaults={'beschrijving': beschrijving, 'start_tijd': start})

        for ouder in school.gebruikers.filter(role='ouder')[:10]:
            koppeling = StudentGuardian.objects.filter(guardian=ouder).first()
            if not koppeling:
                continue
            titel = 'OP-drachten ' + koppeling.student.voornaam + ' 2026-2027'
            Document.objects.get_or_create(
                school=school, student=koppeling.student, kind='OPP',
                defaults={'titel': titel})

        self.stdout.write(self.style.SUCCESS(
            'Fase-2 seed: ' + str(AgendaItem.objects.filter(school=school).count())
            + ' agenda-items, ' + str(Document.objects.filter(school=school).count())
            + ' documenten.'))
