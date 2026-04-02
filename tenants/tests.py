from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient

from audit.models import AuditLog
from config.middleware import TenantMiddleware
from tenants.models import Tenant, TenantUser


class TenantMiddlewareTests(TestCase):
	def setUp(self):
		self.factory = RequestFactory()
		self.middleware = TenantMiddleware(lambda request: None)
		self.tenant = Tenant.objects.create(name='Acme', slug='acme')

	def test_missing_x_tenant_header_returns_403(self):
		request = self.factory.get('/api/leads/')
		response = self.middleware.process_request(request)
		self.assertEqual(response.status_code, 403)
		self.assertIn('Missing X-Tenant header', response.content.decode())

	def test_inactive_tenant_returns_403(self):
		self.tenant.is_active = False
		self.tenant.save(update_fields=['is_active'])

		request = self.factory.get('/api/leads/', HTTP_X_TENANT='acme')
		response = self.middleware.process_request(request)
		self.assertEqual(response.status_code, 403)
		self.assertIn('Tenant inactive', response.content.decode())

	def test_auth_routes_are_skipped_and_regular_requests_attach_tenant(self):
		auth_request = self.factory.get('/api/auth/register-tenant/')
		self.assertIsNone(self.middleware.process_request(auth_request))

		request = self.factory.get('/api/leads/', HTTP_X_TENANT='acme')
		response = self.middleware.process_request(request)
		self.assertIsNone(response)
		self.assertEqual(request.tenant.id, self.tenant.id)

	def test_subdomain_without_header_returns_403(self):
		request = self.factory.get('/api/leads/', HTTP_HOST='acme.testserver')
		response = self.middleware.process_request(request)
		self.assertEqual(response.status_code, 403)
		self.assertIn('Missing X-Tenant header', response.content.decode())

	def test_subdomain_and_matching_header_attach_tenant(self):
		request = self.factory.get('/api/leads/', HTTP_HOST='acme.testserver', HTTP_X_TENANT='acme')
		response = self.middleware.process_request(request)
		self.assertIsNone(response)
		self.assertEqual(request.tenant.id, self.tenant.id)

	def test_subdomain_and_header_mismatch_returns_403(self):
		Tenant.objects.create(name='Globex', slug='globex')
		request = self.factory.get('/api/leads/', HTTP_HOST='acme.testserver', HTTP_X_TENANT='globex')
		response = self.middleware.process_request(request)
		self.assertEqual(response.status_code, 403)
		self.assertIn('Tenant mismatch', response.content.decode())


class TenantSignalTests(TestCase):
	def test_free_plan_user_limit_signal_blocks_fourth_user(self):
		tenant = Tenant.objects.create(name='Acme', slug='acme', plan=Tenant.PLAN_FREE)

		TenantUser.objects.create_user(username='owner', password='pass1234', tenant=tenant, role=TenantUser.ROLE_OWNER)
		TenantUser.objects.create_user(username='sales1', password='pass1234', tenant=tenant, role=TenantUser.ROLE_SALES)
		TenantUser.objects.create_user(username='sales2', password='pass1234', tenant=tenant, role=TenantUser.ROLE_SALES)

		with self.assertRaises(ValidationError) as ctx:
			TenantUser.objects.create_user(username='sales3', password='pass1234', tenant=tenant, role=TenantUser.ROLE_SALES)

		self.assertIn('User limit reached. Upgrade your plan to add more users.', str(ctx.exception))

	def test_user_created_signal_writes_audit_log(self):
		tenant = Tenant.objects.create(name='Globex', slug='globex', plan=Tenant.PLAN_PRO)
		owner = TenantUser.objects.create_user(username='owner', password='pass1234', tenant=tenant, role=TenantUser.ROLE_OWNER)

		user = TenantUser(username='sales1', tenant=tenant, role=TenantUser.ROLE_SALES)
		user.set_password('pass1234')
		user._actor = owner
		user.save()

		log = AuditLog.objects.get(action='user.created', object_id=str(user.pk))
		self.assertEqual(log.tenant_id, tenant.id)
		self.assertEqual(log.actor_id, owner.id)
		self.assertEqual(log.changes_json['role']['before'], None)
		self.assertEqual(log.changes_json['role']['after'], TenantUser.ROLE_SALES)
		self.assertEqual(log.changes_json['tenant']['after'], tenant.id)


class TenantLoginResolutionTests(TestCase):
	def setUp(self):
		self.client = APIClient()
		self.tenant = Tenant.objects.create(name='Acme', slug='acme')
		self.user = TenantUser.objects.create_user(
			username='owner',
			password='pass1234',
			tenant=self.tenant,
			role=TenantUser.ROLE_OWNER,
		)

	def test_login_rejects_missing_x_tenant_header(self):
		response = self.client.post(
			'/api/auth/login/',
			{'username': 'owner', 'password': 'pass1234'},
			format='json',
			HTTP_HOST='acme.testserver',
		)
		self.assertEqual(response.status_code, 403)
		self.assertIn('Missing X-Tenant header', response.data['detail'])

	def test_login_allows_subdomain_with_matching_header(self):
		response = self.client.post(
			'/api/auth/login/',
			{'username': 'owner', 'password': 'pass1234'},
			format='json',
			HTTP_HOST='acme.testserver',
			HTTP_X_TENANT='acme',
		)
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.data['tenant'], 'acme')

	def test_login_rejects_subdomain_header_mismatch(self):
		response = self.client.post(
			'/api/auth/login/',
			{'username': 'owner', 'password': 'pass1234'},
			format='json',
			HTTP_HOST='acme.testserver',
			HTTP_X_TENANT='globex',
		)
		self.assertEqual(response.status_code, 403)
		self.assertIn('Tenant mismatch', response.data['detail'])


