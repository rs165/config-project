from django.db import models
from django.utils import timezone
from django.conf import settings
import json


class AuditLog(models.Model):
	tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='audit_logs')
	actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
	action = models.CharField(max_length=128)
	object_type = models.CharField(max_length=64, blank=True)
	object_id = models.CharField(max_length=64, blank=True)
	changes = models.TextField(default='{}', blank=True)
	timestamp = models.DateTimeField(default=timezone.now)

	class Meta:
		ordering = ['-timestamp']

	def __str__(self):
		return f"[{self.tenant.slug}] {self.action} @ {self.timestamp.isoformat()}"

	@property
	def changes_json(self):
		try:
			return json.loads(self.changes or '{}')
		except Exception:
			return {}




    