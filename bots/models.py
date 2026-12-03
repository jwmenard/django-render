from django.db import models


class MessageLog(models.Model):
    bot_name = models.CharField(max_length=32, db_index=True)
    chat_id = models.BigIntegerField()
    username = models.CharField(max_length=150, blank=True)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.bot_name}] {self.username or self.chat_id}: {self.text[:40]}"
