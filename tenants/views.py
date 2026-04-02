from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, viewsets
from rest_framework.permissions import BasePermission
from config.permissions import TenantAccessPermission
from .models import TenantUser, Tenant
from .serializers import TenantSerializer, TenantUserCreateSerializer
from rest_framework.authtoken.models import Token
from django.db import transaction
from django.contrib.auth import authenticate
from django.conf import settings
from datetime import datetime, timedelta, timezone
import jwt
from config.tenant_scoping import TenantScopedQuerysetMixin
from config.tenant_resolution import resolve_requested_tenant_slug


class IsAdminOrOwner(BasePermission):
    

    def has_permission(self, request, view):
        user = request.user
        tenant = getattr(request, 'tenant', None)

        if not user or not user.is_authenticated:
            return False

        if not tenant:
            return False

        if user.tenant_id != tenant.id:
            return False

        return user.role in ['owner', 'admin']


class RegisterTenantAPIView(APIView):
    def post(self, request):
        data = request.data.copy()
        tenant_data = {
            'name': data.get('name'),
            'slug': data.get('slug'),
            'plan': data.get('plan', 'free'),
        }
        user_data = {
            'username': data.get('username'),
            'email': data.get('email'),
            'password': data.get('password'),
            'role': TenantUser.ROLE_OWNER,
        }
        with transaction.atomic():
            tenant = Tenant.objects.create(**tenant_data)
            user = TenantUser.objects.create(username=user_data['username'], email=user_data['email'], tenant=tenant, role=user_data['role'])
            user.set_password(user_data['password'])
            user.save()
            token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'tenant': TenantSerializer(tenant).data}, status=status.HTTP_201_CREATED)


class TenantLoginAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        slug, error = resolve_requested_tenant_slug(request)
        if error:
            return Response({'detail': error}, status=status.HTTP_403_FORBIDDEN)

        tenant = Tenant.objects.filter(slug=slug, is_active=True).first()
        if not tenant:
            return Response({'detail': 'Invalid or inactive tenant'}, status=status.HTTP_403_FORBIDDEN)

        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(request, username=username, password=password)
        if not user or user.tenant_id != tenant.id:
            return Response({'detail': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        now = datetime.now(timezone.utc)
        payload = {
            'user_id': user.id,
            'tenant': tenant.slug,
            'role': user.role,
            'iat': int(now.timestamp()),
            'exp': int((now + timedelta(hours=24)).timestamp()),
        }
        access = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
        return Response({'access': access, 'tenant': tenant.slug})


class TenantUserViewSet(TenantScopedQuerysetMixin, viewsets.ModelViewSet):
    serializer_class = TenantUserCreateSerializer
    permission_classes = [TenantAccessPermission, IsAdminOrOwner]
    queryset = TenantUser.objects.all()

    def get_queryset(self):
        return super().get_queryset()

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant, _actor=self.request.user)


class TenantMeAPIView(APIView):
    permission_classes = [TenantAccessPermission]

    def get(self, request):
        tenant = getattr(request, 'tenant', None)
        if not tenant:
            return Response({}, status=status.HTTP_400_BAD_REQUEST)
        return Response(TenantSerializer(tenant).data)

