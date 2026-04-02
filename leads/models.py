from django.db import models
from django.utils import timezone
from django.conf import settings


class ActiveLeadsManager(models.Manager):
	
	def active(self):
		return self.get_queryset().filter(is_deleted=False)

	def get_queryset(self):
		return super().get_queryset().filter(is_deleted=False)


class Lead(models.Model):
	STATUS_NEW = 'new'
	STATUS_CONTACTED = 'contacted'
	STATUS_QUALIFIED = 'qualified'
	STATUS_LOST = 'lost'
	STATUS_CHOICES = [
		(STATUS_NEW, 'New'),
		(STATUS_CONTACTED, 'Contacted'),
		(STATUS_QUALIFIED, 'Qualified'),
		(STATUS_LOST, 'Lost'),
	]

	tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='leads')
	name = models.CharField(max_length=255)
	email = models.EmailField(blank=True, null=True)
	status = models.CharField(max_length=32, choices=STATUS_CHOICES, default=STATUS_NEW)
	assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='leads')
	created_at = models.DateTimeField(default=timezone.now)
	updated_at = models.DateTimeField(auto_now=True)
	is_deleted = models.BooleanField(default=False)

	objects = ActiveLeadsManager()
	all_objects = models.Manager()

	def __str__(self):
		return f"{self.name} ({self.tenant.slug})"

	class Meta:
		ordering = ['-created_at']

