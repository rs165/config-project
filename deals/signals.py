from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Deal
from audit.models import AuditLog
import json
from django.core.serializers.json import DjangoJSONEncoder
from audit.utils import build_created_diff, build_instance_diff, snapshot_instance

@receiver(pre_save, sender=Deal)
def deal_pre_save(sender, instance, **kwargs):
    if not instance.pk:
        instance._pre_save_snapshot = None
        return
    try:
        old = Deal.objects.get(pk=instance.pk)
        instance._pre_save_snapshot = snapshot_instance(old)
    except Deal.DoesNotExist:
        instance._pre_save_snapshot = None


@receiver(post_save, sender=Deal)
def deal_post_save(sender, instance, created, **kwargs):
    actor = getattr(instance, '_actor', None)
    if created:
        AuditLog.objects.create(
            tenant=instance.tenant,
            actor=actor,
            action='deal.created',
            object_type='Deal',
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
            action='deal.updated',
            object_type='Deal',
            object_id=str(instance.pk),
            changes=json.dumps(changes, cls=DjangoJSONEncoder),
        )

    if before.get('stage') != after.get('stage'):
        AuditLog.objects.create(
            tenant=instance.tenant,
            actor=actor,
            action='deal.stage_changed',
            object_type='Deal',
            object_id=str(instance.pk),
            changes=json.dumps({'stage': {'before': before.get('stage'), 'after': after.get('stage')}}, cls=DjangoJSONEncoder),
        )
