from rest_framework import serializers
from .models import Deal


class DealSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deal
        fields = ['id', 'tenant', 'lead', 'name', 'value', 'stage', 'actual_close_date', 'created_at', 'updated_at']
        read_only_fields = ['tenant', 'actual_close_date', 'created_at', 'updated_at']

    def validate_lead(self, value):
        request = self.context.get('request')
        if value and request is not None:
            tenant = getattr(request, 'tenant', None)
            if tenant and getattr(value, 'tenant', None) != tenant:
                raise serializers.ValidationError('Lead must belong to the same tenant')
            if request.user.role == 'sales_rep' and value.assigned_to_id != request.user.id:
                raise serializers.ValidationError('Sales reps can only create deals for their assigned leads')
        return value

    def validate_stage(self, value):
        request = self.context.get('request')
        if request is not None and request.method == 'POST':
            if value != Deal.STAGE_PROPOSAL:
                raise serializers.ValidationError('New deals must start in the proposal stage')

        if self.instance and self.instance.stage != value:
            allowed = Deal.ALLOWED_TRANSITIONS.get(self.instance.stage, set())
            if value not in allowed:
                raise serializers.ValidationError('Invalid deal stage transition')
        return value

    def create(self, validated_data):
        actor = validated_data.pop('_actor', None)
        deal = Deal(**validated_data)
        if actor is not None:
            deal._actor = actor
        deal.save()
        return deal

    def update(self, instance, validated_data):
        actor = validated_data.pop('_actor', None)
        validated_data.pop('tenant', None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if actor is not None:
            instance._actor = actor
        instance.save()
        return instance

