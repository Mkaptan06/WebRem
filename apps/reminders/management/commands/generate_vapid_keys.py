"""Generate VAPID keys for local environment configuration."""
import base64

from cryptography.hazmat.primitives import serialization
from django.core.management.base import BaseCommand
from py_vapid import Vapid


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


class Command(BaseCommand):
    help = "Print a new VAPID key pair once; keep the private value secret."

    def handle(self, *args, **options):
        vapid = Vapid()
        vapid.generate_keys()
        public_key = vapid.public_key.public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint,
        )
        private_key = vapid.private_key.private_bytes(
            serialization.Encoding.DER,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        self.stdout.write(f"VAPID_PUBLIC_KEY={_base64url(public_key)}")
        self.stdout.write(f"VAPID_PRIVATE_KEY={_base64url(private_key)}")
        self.stdout.write("VAPID_CLAIMS_EMAIL=mailto:your-email@example.com")
        self.stdout.write(
            self.style.WARNING(
                "Private key'i yalnızca .env ve Vercel ortam değişkenlerine koy; repoya ekleme."
            )
        )
