from rest_framework import serializers

from .models import ExecutionHistory


class ExecutionHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExecutionHistory
        fields = [
            "id",
            "report_date",
            "started_at",
            "finished_at",
            "status",
            "attempts",
            "duration_seconds",
            "error_message",
            "created_at",
        ]
        read_only_fields = fields