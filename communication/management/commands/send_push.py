import time
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from communication.push import dispatch
from communication.comfort import personal_reminders

class Command(BaseCommand):
    help = 'Verstuur klaarstaande webpushmeldingen; --loop voor de workercontainer.'
    def add_arguments(self, parser):
        parser.add_argument('--loop', action='store_true')
    def handle(self, *args, **options):
        if not settings.WEBPUSH_PRIVATE_KEY or not settings.WEBPUSH_SUBJECT:
            raise CommandError('Stel WEBPUSH_PRIVATE_KEY en WEBPUSH_SUBJECT in.')
        while True:
            close_old_connections()
            self.stdout.write(f'{dispatch()} meldingen verwerkt.')
            self.stdout.write(f'{personal_reminders()} persoonlijke herinneringen verwerkt.')
            if not options['loop']: break
            time.sleep(15)
