from rest_framework import serializers
from .models import Lead


class LeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = ['id', 'tenant', 'name', 'email', 'status', 'assigned_to', 'created_at', 'updated_at']
        read_only_fields = ['tenant', 'created_at', 'updated_at']

    def validate_assigned_to(self, value):
        request = self.context.get('request')
        if value and request is not None:
            tenant = getattr(request, 'tenant', None)
            if tenant and getattr(value, 'tenant', None) != tenant:
                raise serializers.ValidationError('Assignee must belong to the same tenant')
            if value.role != 'sales_rep':
                raise serializers.ValidationError('Assignee must be a sales rep')
            if request.user.role == 'sales_rep' and value.id != request.user.id:
                raise serializers.ValidationError('Sales reps can only assign leads to themselves')
        return value

    def create(self, validated_data):
        actor = validated_data.pop('_actor', None)
        lead = Lead(**validated_data)
        if actor is not None:
            lead._actor = actor
        lead.save()
        return lead

    def update(self, instance, validated_data):
        actor = validated_data.pop('_actor', None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if actor is not None:
            instance._actor = actor
        instance.save()
        return instance

