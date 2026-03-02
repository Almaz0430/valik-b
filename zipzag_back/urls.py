"""
URL configuration for zipzag_back project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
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
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import AllowAny
from .views import robots_txt
from .legacy_urls import get_legacy_patterns


schema_view = get_schema_view(
   openapi.Info(
      title="Duken Api",
      default_version='v1',
      description="При проблемах умоляйте Панду",
   ),
   public=True,
   permission_classes=(AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    
    # Legacy API endpoints for frontend compatibility
    path('api/', include((get_legacy_patterns(), 'legacy'))),
    
    # New Django backend endpoints
    path('buyer/', include('buyer.urls')),
    path('vendor/', include('vendor.urls')),
    path('product/', include('product.urls')),
    path('sell/', include('sell.urls')),
    path('aws/', include('aws_storage.urls')),
    path("robots.txt", robots_txt),
    # path('landing/', include('landing.urls')),
    # path('vendor_employee/', include('vendor_employee.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)