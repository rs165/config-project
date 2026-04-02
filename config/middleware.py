from django.http import HttpResponseForbidden
from django.utils.deprecation import MiddlewareMixin
from django.utils import timezone
from django.core.cache import cache
from tenants.models import Tenant
import logging
from config.tenant_resolution import resolve_requested_tenant_slug

logger = logging.getLogger(__name__)

class TenantMiddleware(MiddlewareMixin):
    PLAN_LIMITS = {
        Tenant.PLAN_FREE: 100,
        Tenant.PLAN_PRO: 1000,
    }

    def process_request(self, request):
        path = request.path or ''
        if path.startswith('/api/auth/') or path.startswith('/admin/'):
            return None

        slug, error = resolve_requested_tenant_slug(request)
        if error:
            return HttpResponseForbidden(error)

        try:
            tenant = Tenant.objects.get(slug=slug)
        except Tenant.DoesNotExist:
            return HttpResponseForbidden('Invalid tenant')
        if not tenant.is_active:
            return HttpResponseForbidden('Tenant inactive')

     
        limit = self.PLAN_LIMITS.get(tenant.plan)
        if limit:
            key = f"tenant-rate:{tenant.slug}:{timezone.now().date().isoformat()}"
            count = cache.get(key, 0) + 1
            cache.set(key, count, 60 * 60 * 24)
            if count > limit:
                return HttpResponseForbidden('Tenant rate limit reached for current plan')

        request.tenant = tenant
        user = getattr(request, 'user', None)
        logger.info(
            "Tenant request: tenant=%s user=%s endpoint=%s timestamp=%s",
            tenant.slug,
            getattr(user, 'username', None),
            path,
            timezone.now().isoformat(),
        )
        return None
