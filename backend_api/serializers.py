from rest_framework import serializers

from .models import Job


class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = [
            "id",
            "tenant",
            "idempotency_key",
            "payload",
            "status",
            "result",
            "error_message",
            "created_at",
            "updated_at",
        ]
