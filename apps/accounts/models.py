"""Kimlik doğrulama denemeleri için sınırlama sayacı."""
from django.db import models


class AuthRateLimitBucket(models.Model):
    key = models.CharField(max_length=64, unique=True)
    window_started_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Kimlik doğrulama istek sınırı"
        verbose_name_plural = "Kimlik doğrulama istek sınırları"
