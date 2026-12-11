from getpass import getpass
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from accounts.models import School, AppUser

class Command(BaseCommand):
    help = 'Maak een school en instantiebeheerder zonder demoaccounts.'
    def add_arguments(self, parser):
        parser.add_argument('--school', required=True)
        parser.add_argument('--username', required=True)
        parser.add_argument('--email', required=True)
    @transaction.atomic
    def handle(self, *args, **options):
        if AppUser.objects.filter(username=options['username']).exists():
            raise CommandError('Gebruikersnaam bestaat al; bestaande accounts worden niet gewijzigd.')
        user = AppUser(username=options['username'], email=options['email'], role='beheerder', is_staff=True, is_superuser=True)
        password = getpass('Wachtwoord: ')
        if password != getpass('Herhaal wachtwoord: '):
            raise CommandError('Wachtwoorden verschillen.')
        try: validate_password(password, user)
        except ValidationError as exc: raise CommandError('; '.join(exc.messages))
        user.school, _ = School.objects.get_or_create(naam=options['school'])
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS('School en beheerder aangemaakt.'))
