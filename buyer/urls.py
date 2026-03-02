from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import *

urlpatterns = [
    path('register/', BuyerRegistrationView.as_view(), name='buyer_register'),
    path('login/', BuyerLoginView.as_view(), name='buyer_login'),
    path('profile/update/<int:id>/', BuyerProfileUpdateView.as_view(), name='buyer_profile_update'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', BuyerLogoutView.as_view(), name='buyer_logout'),
    path('api/buyer/<int:id>/', BuyerDetailView.as_view(), name='buyer-detail'),
    path('api/buyer/', BuyerListView.as_view(), name='buyer-list'),
    # path('api/address/<int:id>/', BuyerAddresUpdateView.as_view(), name='buyer-addres'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('buyer/<str:phone>/', BuyerDetailByPhoneView.as_view(), name='buyer-detail-by-phone'),
    path('shop/', ShopPostView.as_view(), name='shop-create'),
    path('shop/<int:id>/', ShopGetView.as_view(), name='shop-detail'),
    path('firm/', FirmPostView.as_view(), name='firm-create'),
    path('firm/<int:id>/', FirmGetView.as_view(), name='firm-detail'),
    path('shop/update/<int:id>/', ShopUpdateView.as_view(), name='shop-update'),
    path('firm/update/<int:id>/', FirmUpdateView.as_view(), name='firm-update'),
    path('shops/buyer/<int:buyer_id>/', ShopListByBuyerView.as_view(), name='shops-by-buyer'),
    path('firms/buyer/<int:buyer_id>/', FirmListByBuyerView.as_view(), name='firms-by-buyer'),
    path('main-dash/<int:buyer_id>/', BuyerMainDashboardView.as_view(), name='main-dash'),
    path('firms/shop/<int:shop_id>/', FirmListByShopView.as_view(), name='firm-by-shop'),
    path('change-password/', BuyerChangePasswordView.as_view(), name='buyer-change-password'),

]