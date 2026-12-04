from django.conf import settings
from django.db import models


class SenderIdentity(models.Model):
    """A Telegram account allowed to post into one person's bin."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="senders",
    )
    telegram_user_id = models.BigIntegerField(unique=True)
    telegram_username = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"tg:{self.telegram_user_id} → {self.user}"


class Capture(models.Model):
    """One thought. Exactly one owner, always."""
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="captures",
    )
    source_channel = models.CharField(max_length=32, default="telegram")
    raw_text = models.TextField()
    received_at = models.DateTimeField(auto_now_add=True)
    lifecycle_state = models.CharField(max_length=16, default="new")
    processing_status = models.CharField(max_length=16, default="ready")

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return self.raw_text[:60]


class TelegramUpdate(models.Model):
    """Every update we've already handled. This is what stops duplicates."""
    update_id = models.BigIntegerField(unique=True)
    received_at = models.DateTimeField(auto_now_add=True)


class RejectedInbound(models.Model):
    """Unknown senders. A log for YOU, never a queue for the user."""
    telegram_user_id = models.BigIntegerField()
    telegram_username = models.CharField(max_length=64, blank=True)
    preview = models.CharField(max_length=200, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
