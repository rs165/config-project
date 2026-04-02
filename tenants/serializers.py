from rest_framework import serializers
from .models import Tenant, TenantUser
from django.core.exceptions import ValidationError as DjangoValidationError


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ['id', 'name', 'slug', 'is_active', 'plan', 'max_users', 'created_at']


class TenantUserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = TenantUser
        fields = ['id', 'username', 'email', 'password', 'tenant', 'role']
        read_only_fields = ['tenant']

    def create(self, validated_data):
        actor = validated_data.pop('_actor', None)
        password = validated_data.pop('password')
        user = TenantUser(**validated_data)
        if actor is not None:
            user._actor = actor
        user.set_password(password)
        try:
            user.save()
        except DjangoValidationError as exc:
            detail = getattr(exc, 'message_dict', None) or {'error': exc.messages}
            raise serializers.ValidationError(detail)
        return user

    def update(self, instance, validated_data):
        validated_data.pop('tenant', None)
        password = validated_data.pop('password', None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
        instance._actor = self.context.get('request').user
        instance.save()
        return instance

