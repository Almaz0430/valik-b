"""
URL mapping for legacy Node.js API endpoints to Django endpoints
This provides backward compatibility with existing frontend
"""

from django.urls import path, include
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

def api_info(request):
    """API information endpoint"""
    return JsonResponse({
        'message': 'Valik API - Django Backend',
        'version': '2.0.0',
        'status': 'running',
        'documentation': '/swagger/'
    })

# Legacy endpoint mappings
legacy_patterns = [
    # API info
    path('', api_info, name='api-info'),
    
    # Auth endpoints - map to buyer/vendor auth
    path('auth/login/', include('buyer.urls')),
    path('auth/register/', include('buyer.urls')),
    
    # Products - map to product app
    path('products/', include('product.urls')),
    path('products/<int:id>/', include('product.urls')),
    
    # Orders - map to sell app  
    path('orders/', include('sell.urls')),
    path('orders/<int:id>/', include('sell.urls')),
    
    # Categories - map to product app
    path('categories/', include('product.urls')),
    
    # Suppliers - map to vendor app
    path('supplier/', include('vendor.urls')),
    path('suppliers/', include('vendor.urls')),
    
    # Search - map to product app
    path('search/', include('product.urls')),
    
    # Brands - could be added to product app
    # path('brands/', include('product.urls')),
    
    # Units - could be added to product app
    # path('units/', include('product.urls')),
    
    # Users - map to buyer/vendor apps
    path('users/', include('buyer.urls')),
    
    # Manager endpoints - could be added later
    # path('managers/', include('management.urls')),
]

def get_legacy_patterns():
    """Return legacy URL patterns"""
    return legacy_patterns
