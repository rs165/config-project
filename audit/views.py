from rest_framework import viewsets
from config.permissions import TenantAccessPermission
from .models import AuditLog
from .serializers import AuditLogSerializer
from config.tenant_scoping import TenantScopedQuerysetMixin


class AuditLogViewSet(TenantScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [TenantAccessPermission]
    queryset = AuditLog.objects.all()

    def get_queryset(self):
        if hasattr(self.request.user, 'role') and self.request.user.role in ('owner', 'admin'):
            tenant = getattr(self.request, 'tenant', None)
            if not tenant:
                return AuditLog.objects.none()
            return AuditLog.objects.filter(tenant=tenant)
        return AuditLog.objects.none()


