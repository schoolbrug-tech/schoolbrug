from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import LoginRateBucket,LoginEmailChallenge

class Command(BaseCommand):
    help = 'Verwijder verlopen, gehashte inlogbegrenzingsrecords ouder dan één dag.'
    def handle(self,*args,**options):
        count,_=LoginRateBucket.objects.filter(window_start__lt=timezone.now()-timedelta(days=1)).delete()
        codes,_=LoginEmailChallenge.objects.filter(expires_at__lt=timezone.now()).delete()
        self.stdout.write(f'{count} verlopen inlogrecords en {codes} verlopen inlogcodes verwijderd.')
