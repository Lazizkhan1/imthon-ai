from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    attachment = serializers.FileField()

    class Meta:
        model = Notification
        fields = ["id", "message", "created_at", "attachment", "url"]
        read_only_fields = fields
