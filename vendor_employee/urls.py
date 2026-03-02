from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import *

urlpatterns = [
    path('create/', CreateEmployeeAPIView.as_view(), name='employee-create'),
    path('reset-password/', ResetEmployeePasswordView.as_view(), name='employee-reset-password'),
    path('otp/request/', OTPRequestView.as_view(), name='employee-otp-request'),
    path('otp/verify/', OTPVerifyView.as_view(), name='employee-otp-verify'),
    path('employees/vendor/<int:vendor_id>/', EmployeeListView.as_view(), name='employee-list'),
    path('employees/<uuid:id>/', EmployeeUpdateStatusView.as_view(), name='employee-update'),
    path('employee/login/', EmployeeLoginView.as_view(), name='employee-login'),
#################
    path('courier_cars/vendor/<int:vendor_id>/', CourierCarByVendorView.as_view(), name='courier-cars-by-vendor'),
    path('courier_cars/employee/<uuid:employee_id>/', CourierCarByEmployeeView.as_view(), name='courier-cars-by-employee'),
    path('courier_cars/create/', CourierCarCreateView.as_view(), name='courier-car-create'),
    path('courier_cars/<int:pk>/update/', CourierCarUpdateView.as_view(), name='courier-car-update'),
    path('courier_cars/<int:pk>/status/', CourierCarStatusUpdateView.as_view(), name='courier-car-status-update'),
    path('courier_cars/<int:pk>/', CourierCarDetailView.as_view(), name='courier-car-detail'),

]
