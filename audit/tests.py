from django.test import TestCase
from rest_framework.test import APIClient

from audit.models import AuditLog
from tenants.models import Tenant, TenantUser


class AuditIsolationTests(TestCase):
	def setUp(self):
		self.client = APIClient()
		self.tenant_a = Tenant.objects.create(name='Acme', slug='acme')
		self.tenant_b = Tenant.objects.create(name='Globex', slug='globex')
		self.owner_a = TenantUser.objects.create_user(username='owner_a', password='pass1234', tenant=self.tenant_a, role=TenantUser.ROLE_OWNER)
		self.owner_b = TenantUser.objects.create_user(username='owner_b', password='pass1234', tenant=self.tenant_b, role=TenantUser.ROLE_OWNER)

		AuditLog.objects.create(tenant=self.tenant_a, actor=self.owner_a, action='lead.created', object_type='Lead', object_id='1', changes='{}')
		AuditLog.objects.create(tenant=self.tenant_b, actor=self.owner_b, action='lead.created', object_type='Lead', object_id='2', changes='{}')

	def test_owner_can_see_only_own_tenant_logs(self):
		self.client.force_authenticate(user=self.owner_a)

		response = self.client.get('/api/tenant/audit-logs/', HTTP_X_TENANT='acme')
		self.assertEqual(response.status_code, 200)
		self.assertEqual(len(response.data), 2)
		self.assertEqual({item['action'] for item in response.data}, {'lead.created', 'user.created'})

	def test_cross_tenant_audit_access_is_forbidden(self):
		self.client.force_authenticate(user=self.owner_a)

		response = self.client.get('/api/tenant/audit-logs/', HTTP_X_TENANT='globex')
		self.assertEqual(response.status_code, 403)

