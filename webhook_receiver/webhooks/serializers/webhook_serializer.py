from rest_framework import serializers
from webhooks.models import WebhookEvent


class WebhookSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEvent
        fields = [
            "event_id",
            "event_type",
            "payload",
            "status",
            "attempts",
            "last_error",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["status", "attempts", "last_error", "created_at", "updated_at"]

    def validate_event_id(self, value):
        if not value or not str(value).strip():
            raise serializers.ValidationError("Event ID cannot be empty.")
        return str(value).strip()

    def validate_event_type(self, value):
        if not value or not str(value).strip():
            raise serializers.ValidationError("Event type cannot be empty.")
        return str(value).strip()

    def validate_payload(self, value):
        if value is None:
            raise serializers.ValidationError("Payload is required.")
        if not isinstance(value, dict):
            raise serializers.ValidationError("Payload must be a JSON object.")
        return value
