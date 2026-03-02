from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import *

urlpatterns = [
    path('register/', VendorRegistrationView.as_view(), name='vendor_register'),
    path('login/', VendorLoginView.as_view(), name='vendor_login'),
    path('profile/update/<int:id>/', VendorProfileUpdateView.as_view(), name='vendor_profile_update'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', VendorLogoutView.as_view(), name='vendor_logout'),
    path('api/vendor/<int:id>/', VendorDetailView.as_view(), name='vendor-detail'),
    path('api/vendor/', VendorListView.as_view(), name='vendor-list'),
    path('api/address/<int:id>/', VendorAddresUpdateView.as_view(), name='vendor-address'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('vendors/<int:id>/minimum-order-amount/', MinOrderAmountUpdateView.as_view(), name='update-minimum-order-amount'),
    path('vendor/stats/', VendorStatsView.as_view(), name='vendor-weekly-stats'),
    path('change-password/', VendorChangePasswordView.as_view(), name='buyer-change-password'),

]