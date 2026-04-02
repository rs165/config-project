from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from .models import TenantUser, Tenant
from audit.models import AuditLog
import json
from django.core.serializers.json import DjangoJSONEncoder
from audit.utils import build_created_diff


@receiver(pre_save, sender=TenantUser)
def enforce_user_limit(sender, instance, **kwargs):
   
    if getattr(instance, 'is_superuser', False):
        return
    tenant_id = getattr(instance, 'tenant_id', None)
    if tenant_id is None:
        return

    try:
        tenant = Tenant.objects.get(pk=tenant_id)
    except Tenant.DoesNotExist:
        return

   
    if instance.pk:
        try:
            old = TenantUser.objects.get(pk=instance.pk)
        except TenantUser.DoesNotExist:
            old = None
        if old and old.tenant_id == tenant_id:
            return

    limit = tenant.max_users or (3 if tenant.plan == tenant.PLAN_FREE else 10 if tenant.plan == tenant.PLAN_PRO else 999999)
    current = tenant.users.count()
    if current >= limit:
        raise ValidationError({"error": "User limit reached. Upgrade your plan to add more users."})


@receiver(post_save, sender=TenantUser)
def tenantuser_post_save(sender, instance, created, **kwargs):
  
    actor = getattr(instance, '_actor', None)
    if created and instance.tenant:
        AuditLog.objects.create(
            tenant=instance.tenant,
            actor=actor,
            action='user.created',
            object_type='TenantUser',
            object_id=str(instance.pk),
            changes=json.dumps(build_created_diff(instance), cls=DjangoJSONEncoder)
        )
