"""Kimlik doğrulama uç noktaları için paylaşılabilir servisler."""
import hashlib
import hmac
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import AuthRateLimitBucket


def is_rate_limited(scope, identifier, *, limit, window):
    """İstek sayacını veritabanında atomik güncelleyip sınır durumunu bildir."""
    digest = hmac.new(
        settings.SECRET_KEY.encode(),
        f"{scope}:{identifier}".encode(),
        hashlib.sha256,
    ).hexdigest()
    now = timezone.now()

    with transaction.atomic():
        bucket, _ = AuthRateLimitBucket.objects.get_or_create(
            key=digest,
            defaults={"window_started_at": now},
        )
        bucket = AuthRateLimitBucket.objects.select_for_update().get(pk=bucket.pk)

        if now - bucket.window_started_at >= window:
            bucket.window_started_at = now
            bucket.attempts = 0

        if bucket.attempts >= limit:
            bucket.save(update_fields=["window_started_at", "updated_at"])
            return True

        bucket.attempts += 1
        bucket.save(update_fields=["window_started_at", "attempts", "updated_at"])

    return False


LOGIN_ATTEMPT_LIMIT = 10
LOGIN_ATTEMPT_WINDOW = timedelta(minutes=15)
REGISTER_ATTEMPT_LIMIT = 5
REGISTER_ATTEMPT_WINDOW = timedelta(hours=1)
