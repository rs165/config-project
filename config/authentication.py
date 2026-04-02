import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication, exceptions


class TenantJWTAuthentication(authentication.BaseAuthentication):
    keyword = 'Bearer'

    def authenticate(self, request):
        auth_header = authentication.get_authorization_header(request).decode('utf-8')
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None

        token = parts[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError as exc:
            raise exceptions.AuthenticationFailed('Token has expired') from exc
        except jwt.InvalidTokenError as exc:
            raise exceptions.AuthenticationFailed('Invalid token') from exc

        user_id = payload.get('user_id')
        token_tenant = payload.get('tenant')
        if not user_id or not token_tenant:
            raise exceptions.AuthenticationFailed('Invalid token payload')

        tenant = getattr(request, 'tenant', None)
        if tenant and tenant.slug != token_tenant:
            raise exceptions.AuthenticationFailed('Token tenant mismatch')

        User = get_user_model()
        try:
            user = User.objects.get(pk=user_id, is_active=True)
        except User.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed('User not found') from exc

        if user.tenant_id and token_tenant != user.tenant.slug:
            raise exceptions.AuthenticationFailed('Token user mismatch')

        return (user, token)

