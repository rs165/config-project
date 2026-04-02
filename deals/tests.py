from django.test import TestCase

from audit.models import AuditLog
from deals.models import Deal
from leads.models import Lead
from tenants.models import Tenant, TenantUser


class DealSignalTests(TestCase):
	def setUp(self):
		self.tenant = Tenant.objects.create(name='Acme', slug='acme')
		self.owner = TenantUser.objects.create_user(username='owner', password='pass1234', tenant=self.tenant, role=TenantUser.ROLE_OWNER)
		self.sales = TenantUser.objects.create_user(username='sales', password='pass1234', tenant=self.tenant, role=TenantUser.ROLE_SALES)
		self.lead = Lead.objects.create(name='Buyer', tenant=self.tenant, assigned_to=self.sales)

	def test_deal_created_signal_writes_audit_log(self):
		deal = Deal(tenant=self.tenant, lead=self.lead, name='Deal 1', value='100.00', stage=Deal.STAGE_PROPOSAL)
		deal._actor = self.owner
		deal.save()

		log = AuditLog.objects.get(action='deal.created', object_id=str(deal.pk))
		self.assertEqual(log.tenant_id, self.tenant.id)
		self.assertEqual(log.actor_id, self.owner.id)
		self.assertEqual(log.changes_json['name']['before'], None)
		self.assertEqual(log.changes_json['name']['after'], 'Deal 1')
		self.assertEqual(log.changes_json['stage']['after'], Deal.STAGE_PROPOSAL)

	def test_stage_change_signal_writes_diff_and_closed_lost_updates_lead(self):
		deal = Deal.objects.create(tenant=self.tenant, lead=self.lead, name='Deal 1', value='100.00', stage=Deal.STAGE_PROPOSAL)

		deal.stage = Deal.STAGE_NEGOTIATION
		deal._actor = self.owner
		deal.save()

		stage_log = AuditLog.objects.filter(action='deal.stage_changed', object_id=str(deal.pk)).latest('timestamp')
		self.assertEqual(stage_log.changes_json['stage']['before'], Deal.STAGE_PROPOSAL)
		self.assertEqual(stage_log.changes_json['stage']['after'], Deal.STAGE_NEGOTIATION)

		deal.stage = Deal.STAGE_CLOSED_LOST
		deal._actor = self.owner
		deal.save()
		self.lead.refresh_from_db()
		self.assertEqual(self.lead.status, Lead.STATUS_LOST)

		won_deal = Deal.objects.create(tenant=self.tenant, lead=self.lead, name='Deal 2', value='200.00', stage=Deal.STAGE_NEGOTIATION)
		won_deal.stage = Deal.STAGE_CLOSED_WON
		won_deal._actor = self.owner
		won_deal.save()
		won_deal.refresh_from_db()
		self.assertIsNotNone(won_deal.actual_close_date)

