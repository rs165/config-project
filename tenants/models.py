from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Tenant(models.Model):
	PLAN_FREE = 'free'
	PLAN_PRO = 'pro'
	PLAN_ENTERPRISE = 'enterprise'
	PLAN_CHOICES = [
		(PLAN_FREE, 'Free'),
		(PLAN_PRO, 'Pro'),
		(PLAN_ENTERPRISE, 'Enterprise'),
	]

	name = models.CharField(max_length=255)
	slug = models.SlugField(unique=True)
	is_active = models.BooleanField(default=True)
	plan = models.CharField(max_length=32, choices=PLAN_CHOICES, default=PLAN_FREE)
	max_users = models.IntegerField(default=3)
	created_at = models.DateTimeField(default=timezone.now)

	def save(self, *args, **kwargs):
		if self.plan == self.PLAN_FREE:
			self.max_users = 3
		elif self.plan == self.PLAN_PRO:
			self.max_users = 10
		else:
			self.max_users = 999999
		super().save(*args, **kwargs)

	def __str__(self):
		return self.name


class TenantUser(AbstractUser):
	ROLE_OWNER = 'owner'
	ROLE_ADMIN = 'admin'
	ROLE_SALES = 'sales_rep'
	ROLE_CHOICES = [
		(ROLE_OWNER, 'Owner'),
		(ROLE_ADMIN, 'Admin'),
		(ROLE_SALES, 'Sales Rep'),
	]

	tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='users', null=True, blank=True)
	role = models.CharField(max_length=32, choices=ROLE_CHOICES, default=ROLE_SALES)
	is_active = models.BooleanField(default=True)

	def __str__(self):
		tenant_part = self.tenant.slug if self.tenant else 'system'
		return f"{self.username} @ {tenant_part}"

