from django.conf import settings


LOCAL_HOSTNAMES = {'localhost', '127.0.0.1', 'testserver'}


def _request_host(request):
    forwarded_host = request.META.get('HTTP_X_FORWARDED_HOST')
    raw_host = forwarded_host or request.META.get('HTTP_HOST') or request.META.get('SERVER_NAME', '')
    host = (raw_host or '').split(':', 1)[0].strip().lower()
    return host


def _header_slug(request):
    return (request.headers.get('X-Tenant') or request.META.get('HTTP_X_TENANT') or '').strip().lower() or None


def _subdomain_slug(request):
    host = _request_host(request)
    if not host:
        return None

    base_domain = getattr(settings, 'TENANCY_BASE_DOMAIN', '').strip().lower()

    if base_domain and host.endswith(f'.{base_domain}'):
        prefix = host[: -(len(base_domain) + 1)]
        if not prefix:
            return None
        return prefix.split('.')[0]

    if host in LOCAL_HOSTNAMES:
        return None

    if '.' in host:
        return host.split('.')[0]

    return None


def resolve_requested_tenant_slug(request):
    subdomain_slug = _subdomain_slug(request)
    header_slug = _header_slug(request)

    strict = bool(getattr(settings, 'TENANCY_STRICT_SUBDOMAIN_HEADER_MATCH', True))

    if not header_slug:
        return None, 'Missing X-Tenant header'

    if strict and subdomain_slug and header_slug and subdomain_slug != header_slug:
        return None, 'Tenant mismatch between subdomain and X-Tenant header'

    return header_slug, None


