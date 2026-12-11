from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from urllib.parse import urlsplit
from accounts.models import AppUser

class Command(BaseCommand):
    help = 'Genereer een persoonlijke eenmalige activatielink. Deel deze privé; verstuurt zelf geen mail.'
    def add_arguments(self, parser):
        parser.add_argument('username')
        parser.add_argument('--base-url', required=True)
    def handle(self, *args, **options):
        user = AppUser.objects.filter(username=options['username'], is_active=True, actief=True).first()
        if not user: raise CommandError('Actieve gebruiker niet gevonden.')
        base = options['base_url'].rstrip('/')
        parsed = urlsplit(base)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc or (not settings.DEBUG and parsed.scheme != 'https'):
            raise CommandError('Gebruik de HTTPS-URL van de school.')
        token = default_token_generator.make_token(user)
        url = reverse('password_reset_confirm', args=[urlsafe_base64_encode(force_bytes(user.pk)), token])
        self.stdout.write(base + url)
