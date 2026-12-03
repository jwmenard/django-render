from django.contrib import admin
from .models import MessageLog


@admin.register(MessageLog)
class MessageLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "username", "chat_id", "text")
    search_fields = ("username", "text", "chat_id")
