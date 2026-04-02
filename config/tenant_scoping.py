class TenantScopedQuerysetMixin:
    tenant_lookup_field = 'tenant'

    def get_tenant(self):
        return getattr(self.request, 'tenant', None)

    def scope_queryset(self, queryset):
        tenant = self.get_tenant()
        if not tenant:
            return queryset.none()
        return queryset.filter(**{self.tenant_lookup_field: tenant})

    def get_queryset(self):
        return self.scope_queryset(super().get_queryset())

