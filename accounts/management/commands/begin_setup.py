import secrets
from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from accounts.models import AppUser, InstallationSetup, School
from accounts.onboarding import key_digest


class Command(BaseCommand):
    help = 'Open de eerste browserinstallatie met een eenmalige sleutel (24 uur geldig).'

    @transaction.atomic
    def handle(self, *args, **options):
        if AppUser.objects.exists() or School.objects.exists():
            raise CommandError('Deze installatie bevat al een school of gebruikers. Meld aan als beheerder; de installatie wordt niet heropend.')
        state, _ = InstallationSetup.objects.select_for_update().get_or_create(pk=1,
            defaults={'expires_at': timezone.now()})
        token = secrets.token_urlsafe(32)
        state.token_digest = key_digest(token)
        state.expires_at = timezone.now() + timedelta(hours=24)
        state.save()
        self.stdout.write('Open https://<schoolhost>/accounts/setup/ en vul deze sleutel in. Deel deze niet met ouders of leraren.')
        self.stdout.write(token)
