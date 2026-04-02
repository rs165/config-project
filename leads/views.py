from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import BasePermission
from config.permissions import TenantAccessPermission
from .models import Lead
from .serializers import LeadSerializer
from config.tenant_scoping import TenantScopedQuerysetMixin


class IsLeadAdminOrOwner(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in ('DELETE',):
            return user.role in ('owner', 'admin')
        return True


class LeadViewSet(TenantScopedQuerysetMixin, viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [TenantAccessPermission, IsLeadAdminOrOwner]
    queryset = Lead.objects.select_related('assigned_to', 'tenant')

    def get_queryset(self):
        qs = super().get_queryset().filter(is_deleted=False)
        user = self.request.user
        if hasattr(user, 'role') and user.role == 'sales_rep':
            qs = qs.filter(assigned_to=user)
        return qs

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant, _actor=self.request.user)

    def perform_update(self, serializer):
        serializer.save(_actor=self.request.user)

    def destroy(self, request, *args, **kwargs):
        lead = self.get_object()
        if request.user.role not in ('owner', 'admin'):
            return Response({'detail': 'Only admin/owner can delete leads'}, status=status.HTTP_403_FORBIDDEN)
        lead.is_deleted = True
        lead._actor = request.user
        lead.save(update_fields=['is_deleted', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        if request.user.role not in ('owner', 'admin'):
            return Response({'detail': 'Only admin/owner can assign leads'}, status=status.HTTP_403_FORBIDDEN)

        lead = self.get_object()
        user_id = request.data.get('user_id')
        from tenants.models import TenantUser
        try:
            assignee = TenantUser.objects.get(pk=user_id, tenant=request.tenant, role=TenantUser.ROLE_SALES)
        except TenantUser.DoesNotExist:
            return Response({'detail': 'Invalid sales rep'}, status=status.HTTP_400_BAD_REQUEST)
        lead.assigned_to = assignee
        lead._actor = request.user
        lead.save()
        return Response(self.serializer_class(lead).data)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({}, status=status.HTTP_400_BAD_REQUEST)
        qs = Lead.objects.filter(tenant=tenant, is_deleted=False)
        if request.user.role == 'sales_rep':
            qs = qs.filter(assigned_to=request.user)
        data = {}
        for status_choice, _ in Lead.STATUS_CHOICES:
            data[status_choice] = qs.filter(status=status_choice).count()
        return Response(data)


