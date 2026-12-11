import base64
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Genereer VAPID-sleutels. Bewaar private key uitsluitend in .env.'
    def handle(self, *args, **options):
        key = ec.generate_private_key(ec.SECP256R1())
        private = key.private_numbers().private_value.to_bytes(32, 'big')
        public = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.stdout.write('WEBPUSH_PRIVATE_KEY='+base64.urlsafe_b64encode(private).rstrip(b'=').decode())
        self.stdout.write('WEBPUSH_PUBLIC_KEY='+base64.urlsafe_b64encode(public).rstrip(b'=').decode())
