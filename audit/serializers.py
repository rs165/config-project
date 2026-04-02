from rest_framework import serializers
from .models import AuditLog
import json


class AuditLogSerializer(serializers.ModelSerializer):
    changes = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = ['id', 'tenant', 'actor', 'action', 'object_type', 'object_id', 'changes', 'timestamp']
        read_only_fields = ['tenant', 'timestamp']

    def get_changes(self, obj):
        try:
            return json.loads(obj.changes or '{}')
        except Exception:
            return {}
