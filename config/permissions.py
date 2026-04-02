from rest_framework.permissions import BasePermission


class TenantAccessPermission(BasePermission):
   

    def has_permission(self, request, view):
        user = request.user
        tenant = getattr(request, 'tenant', None)
        return bool(user and user.is_authenticated and tenant and user.tenant_id == tenant.id)

