from django.conf import settings
from django.db import models


class Capture(models.Model):
    class SourceChannel(models.TextChoices):
        TELEGRAM = "telegram", "Telegram"
        WEB = "web", "Web"
        EMAIL = "email", "Email"

    class LifecycleState(models.TextChoices):
        NEW = "new", "New"
        REVIEWED = "reviewed", "Reviewed"
        ACTIONED = "actioned", "Actioned"
        ARCHIVED = "archived", "Archived"
        TRASH = "trash", "Trash"

    class ProcessingStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        READY = "ready", "Ready"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="captures",
    )
    source_channel = models.CharField(
        max_length=16,
        choices=SourceChannel.choices,
        default=SourceChannel.TELEGRAM,
    )
    raw_text = models.TextField()
    lifecycle_state = models.CharField(
        max_length=16,
        choices=LifecycleState.choices,
        default=LifecycleState.NEW,
        db_index=True,
    )
    processing_status = models.CharField(
        max_length=16,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.READY,
    )
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"{self.owner} ({self.source_channel}): {self.raw_text[:40]}"
