from django.contrib import admin
from .models import MessageLog


@admin.register(MessageLog)
class MessageLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "bot_name", "username", "chat_id", "text")
    list_filter = ("bot_name",)
    search_fields = ("username", "text", "chat_id")
