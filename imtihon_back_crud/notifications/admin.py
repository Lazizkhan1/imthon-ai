from django.contrib import admin
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import (
    RangeDateFilter,
    RangeNumericFilter,
    RangeDateTimeFilter,
    ChoicesDropdownFilter,
)
from unfold.decorators import display
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = ["id", "message_preview", "created_at", "attachment_link"]
    list_filter = [
        ("created_at"),
    ]
    search_fields = ["message"]
    readonly_fields = ["created_at"]
    list_per_page = 20

    @display(description=_("Сообщение"), label=True)
    def message_preview(self, obj):
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message

    @display(description=_("Вложение"), label=True)
    def attachment_link(self, obj):
        if obj.attachment:
            return f'<a href="{obj.attachment.url}" target="_blank">📎 Скачать</a>'
        return "—"

    attachment_link.allow_tags = True
