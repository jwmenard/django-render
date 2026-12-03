from django.contrib import admin
from .models import Capture


@admin.register(Capture)
class CaptureAdmin(admin.ModelAdmin):
    list_display = (
        "received_at",
        "owner",
        "source_channel",
        "lifecycle_state",
        "processing_status",
        "short_text",
    )
    list_filter = ("source_channel", "lifecycle_state", "processing_status")
    search_fields = ("raw_text", "owner__username", "owner__email")

    @admin.display(description="Text")
    def short_text(self, obj):
        return obj.raw_text[:60]
