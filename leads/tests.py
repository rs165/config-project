from django.test import TestCase

from audit.models import AuditLog
from leads.models import Lead
from tenants.models import Tenant, TenantUser


class LeadSignalTests(TestCase):
	def setUp(self):
		self.tenant = Tenant.objects.create(name='Acme', slug='acme')
		self.owner = TenantUser.objects.create_user(username='owner', password='pass1234', tenant=self.tenant, role=TenantUser.ROLE_OWNER)
		self.sales_1 = TenantUser.objects.create_user(username='sales1', password='pass1234', tenant=self.tenant, role=TenantUser.ROLE_SALES)
		self.sales_2 = TenantUser.objects.create_user(username='sales2', password='pass1234', tenant=self.tenant, role=TenantUser.ROLE_SALES)

	def test_lead_created_signal_writes_audit_log(self):
		lead = Lead(name='Buyer', tenant=self.tenant)
		lead._actor = self.owner
		lead.save()

		log = AuditLog.objects.get(action='lead.created', object_id=str(lead.pk))
		self.assertEqual(log.tenant_id, self.tenant.id)
		self.assertEqual(log.actor_id, self.owner.id)
		self.assertEqual(log.changes_json['name']['before'], None)
		self.assertEqual(log.changes_json['name']['after'], 'Buyer')
		self.assertEqual(log.changes_json['tenant']['after'], self.tenant.id)

	def test_lead_updated_and_reassigned_signals_write_diffs(self):
		lead = Lead.objects.create(name='Buyer', tenant=self.tenant, assigned_to=self.sales_1)

		lead.name = 'Buyer Updated'
		lead.assigned_to = self.sales_2
		lead._actor = self.owner
		lead.save()

		updated_log = AuditLog.objects.filter(action='lead.updated', object_id=str(lead.pk)).latest('timestamp')
		reassigned_log = AuditLog.objects.filter(action='lead.reassigned', object_id=str(lead.pk)).latest('timestamp')

		self.assertEqual(updated_log.changes_json['name']['before'], 'Buyer')
		self.assertEqual(updated_log.changes_json['name']['after'], 'Buyer Updated')
		self.assertEqual(reassigned_log.changes_json['assigned_to']['before'], self.sales_1.id)
		self.assertEqual(reassigned_log.changes_json['assigned_to']['after'], self.sales_2.id)

