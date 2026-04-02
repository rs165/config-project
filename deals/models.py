from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError


class Deal(models.Model):
	STAGE_PROPOSAL = 'proposal'
	STAGE_NEGOTIATION = 'negotiation'
	STAGE_CLOSED_WON = 'closed_won'
	STAGE_CLOSED_LOST = 'closed_lost'

	STAGE_CHOICES = [
		(STAGE_PROPOSAL, 'Proposal'),
		(STAGE_NEGOTIATION, 'Negotiation'),
		(STAGE_CLOSED_WON, 'Closed Won'),
		(STAGE_CLOSED_LOST, 'Closed Lost'),
	]

	tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='deals')
	lead = models.ForeignKey('leads.Lead', on_delete=models.CASCADE, related_name='deals')
	name = models.CharField(max_length=255)
	value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
	stage = models.CharField(max_length=32, choices=STAGE_CHOICES, default=STAGE_PROPOSAL)
	actual_close_date = models.DateField(null=True, blank=True)
	created_at = models.DateTimeField(default=timezone.now)
	updated_at = models.DateTimeField(auto_now=True)

	ALLOWED_TRANSITIONS = {
		STAGE_PROPOSAL: {STAGE_NEGOTIATION},
		STAGE_NEGOTIATION: {STAGE_CLOSED_WON, STAGE_CLOSED_LOST},
		STAGE_CLOSED_WON: set(),
		STAGE_CLOSED_LOST: set(),
	}

	def clean(self):
		if self.lead_id and self.tenant_id and self.lead.tenant_id != self.tenant_id:
			raise ValidationError('Deal lead must belong to the same tenant')

		if not self.pk:
			return

		old = Deal.objects.filter(pk=self.pk).first()
		if old and old.stage != self.stage:
			if self.stage not in self.ALLOWED_TRANSITIONS.get(old.stage, set()):
				raise ValidationError('Invalid deal stage transition')

	def save(self, *args, **kwargs):
		if self.pk:
			old = Deal.objects.filter(pk=self.pk).first()
		else:
			old = None

		self.full_clean()

		if self.stage == self.STAGE_CLOSED_WON and not self.actual_close_date:
			self.actual_close_date = timezone.now().date()

		super().save(*args, **kwargs)

		if old and old.stage != self.stage:
			if self.stage == self.STAGE_CLOSED_LOST:
				lead = self.lead
				lead.status = lead.STATUS_LOST
				lead.save(update_fields=['status'])

	def __str__(self):
		return f"{self.name} ({self.tenant.slug})"

