from urllib.parse import urlparse
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.urls import reverse
from accounts.models import AppUser


class Command(BaseCommand):
    help = 'Maak een persoonlijke wachtwoordlink; verstuur deze zelf via een gecontroleerd kanaal.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--base-url', required=True)

    def handle(self, *args, **options):
        base = options['base_url'].rstrip('/')
        parsed = urlparse(base)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.query or parsed.fragment or parsed.username:
            raise CommandError('Gebruik de publieke HTTPS-basis-URL van de school.')
        try:
            user = AppUser.objects.get(username=options['username'], is_active=True, actief=True)
        except AppUser.DoesNotExist:
            raise CommandError('Geen actief account gevonden.')
        path = reverse('password_reset_confirm', kwargs={'uidb64': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': default_token_generator.make_token(user)})
        self.stdout.write(base + path)
