from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Lead
from audit.models import AuditLog
import json
from django.core.serializers.json import DjangoJSONEncoder
from audit.utils import build_created_diff, build_instance_diff, snapshot_instance

@receiver(pre_save, sender=Lead)
def lead_pre_save(sender, instance, **kwargs):
    if not instance.pk:
        instance._pre_save_snapshot = None
        return
    try:
        old = Lead.all_objects.get(pk=instance.pk)
        instance._pre_save_snapshot = snapshot_instance(old)
    except Lead.DoesNotExist:
        instance._pre_save_snapshot = None


@receiver(post_save, sender=Lead)
def lead_post_save(sender, instance, created, **kwargs):
    actor = getattr(instance, '_actor', None)
    if created:
        AuditLog.objects.create(
            tenant=instance.tenant,
            actor=actor,
            action='lead.created',
            object_type='Lead',
            object_id=str(instance.pk),
            changes=json.dumps(build_created_diff(instance), cls=DjangoJSONEncoder),
        )
        return
    before = instance._pre_save_snapshot or {}
    after = snapshot_instance(instance)
    changes = build_instance_diff(instance, before=before)
    if changes:
        AuditLog.objects.create(
            tenant=instance.tenant,
            actor=actor,
            action='lead.updated',
            object_type='Lead',
            object_id=str(instance.pk),
            changes=json.dumps(changes, cls=DjangoJSONEncoder),
        )

  
    if before.get('assigned_to') != after.get('assigned_to'):
        AuditLog.objects.create(
            tenant=instance.tenant,
            actor=actor,
            action='lead.reassigned',
            object_type='Lead',
            object_id=str(instance.pk),
            changes=json.dumps({'assigned_to': {'before': before.get('assigned_to'), 'after': after.get('assigned_to')}}, cls=DjangoJSONEncoder),
        )
