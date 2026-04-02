from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from config.permissions import TenantAccessPermission
from .models import Deal
from .serializers import DealSerializer
from django.db.models import Sum
from config.tenant_scoping import TenantScopedQuerysetMixin


class DealViewSet(TenantScopedQuerysetMixin, viewsets.ModelViewSet):
    serializer_class = DealSerializer
    permission_classes = [TenantAccessPermission]
    queryset = Deal.objects.select_related('lead', 'tenant')

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == 'sales_rep':
            qs = qs.filter(lead__assigned_to=self.request.user)
        return qs

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant, _actor=self.request.user)

    def perform_update(self, serializer):
        serializer.save(_actor=self.request.user)

    @action(detail=True, methods=['post'], url_path='advance-stage')
    def advance_stage(self, request, pk=None):
        deal = self.get_object()

        if deal.stage in (Deal.STAGE_CLOSED_WON, Deal.STAGE_CLOSED_LOST):
            return Response({'detail': 'Deal already in final stage'}, status=status.HTTP_400_BAD_REQUEST)

        if deal.stage == Deal.STAGE_PROPOSAL:
            next_stage = Deal.STAGE_NEGOTIATION
        else:
            next_stage = request.data.get('stage')
            if next_stage not in (Deal.STAGE_CLOSED_WON, Deal.STAGE_CLOSED_LOST):
                return Response({'detail': 'From negotiation, provide stage as closed_won or closed_lost'}, status=status.HTTP_400_BAD_REQUEST)

        deal.stage = next_stage
        deal._actor = request.user
        try:
            deal.full_clean()
        except Exception as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        deal.save()
        return Response(self.serializer_class(deal).data)

    @action(detail=False, methods=['get'])
    def pipeline(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({}, status=status.HTTP_400_BAD_REQUEST)
        qs = self.get_queryset()
        data = {}
      
        open_stages = [Deal.STAGE_PROPOSAL, Deal.STAGE_NEGOTIATION]
        open_deals_value = qs.filter(stage__in=open_stages).aggregate(total=Sum('value'))['total'] or 0

        for stage, _ in Deal.STAGE_CHOICES:
            stage_qs = qs.filter(stage=stage)
            data[stage] = {
                'count': stage_qs.count(),
                'value': float(stage_qs.aggregate(total=Sum('value'))['total'] or 0)
            }
        data['forecast'] = float(open_deals_value)
        return Response(data)
