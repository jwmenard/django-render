from django.db import models


class MessageLog(models.Model):
    chat_id = models.BigIntegerField()
    username = models.CharField(max_length=150, blank=True)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.username or self.chat_id}: {self.text[:40]}"
