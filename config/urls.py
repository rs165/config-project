"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from leads.views import LeadViewSet
from deals.views import DealViewSet
from tenants.views import RegisterTenantAPIView, TenantUserViewSet, TenantMeAPIView, TenantLoginAPIView
from audit.views import AuditLogViewSet

router = DefaultRouter()
router.register(r'leads', LeadViewSet, basename='lead')
router.register(r'deals', DealViewSet, basename='deal')
router.register(r'tenant/users', TenantUserViewSet, basename='tenant-users')
router.register(r'tenant/audit-logs', AuditLogViewSet, basename='auditlogs')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/register-tenant/', RegisterTenantAPIView.as_view(), name='register-tenant'),
    path('api/auth/login/', TenantLoginAPIView.as_view(), name='tenant-login'),
    path('api/tenant/me/', TenantMeAPIView.as_view(), name='tenant-me'),
    path('api/', include(router.urls)),
]
