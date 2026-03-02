from rest_framework import generics, status, serializers, views
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView, ListAPIView
from .models import Employee
from .serializers import *
from django.contrib.auth import authenticate
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.exceptions import ValidationError




class CreateEmployeeAPIView(generics.CreateAPIView):
    queryset = Employee.objects.all()
    serializer_class = EmployeeCreateSerializer
    permission_classes = [AllowAny]


class ResetEmployeePasswordView(GenericAPIView):
    class ResetSerializer(serializers.Serializer):
        phone = serializers.CharField()

    serializer_class = ResetSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']
            try:
                employee = Employee.objects.get(phone=phone)
                new_password = generate_one_time_password()
                employee.set_password(new_password)
                employee.save()
                send_password_via_whatsapp(phone, new_password)
                return Response({"detail": "Пароль сброшен и отправлен по WhatsApp"})
            except Employee.DoesNotExist:
                return Response({"error": "Сотрудник с таким номером не найден"}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OTPRequestView(GenericAPIView):
    serializer_class = OTPRequestSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"detail": "Код отправлен на WhatsApp"})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OTPVerifyView(GenericAPIView):
    serializer_class = OTPVerifySerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            return Response(serializer.validated_data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

# GET по vendor_id
class EmployeeListView(ListAPIView):
    serializer_class = EmployeeListSerializer

    def get_queryset(self):
        vendor_id = self.kwargs['vendor_id']
        return Employee.objects.filter(vendor_id=vendor_id)

# PUT/PATCH по ID
class EmployeeUpdateStatusView(generics.UpdateAPIView):
    queryset = Employee.objects.all()
    serializer_class = EmployeeStatusUpdateSerializer
    lookup_field = 'id'


class EmployeeLoginView(views.APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=EmployeeLoginSerializer,
        responses={200: openapi.Response('JWT токены')},
        operation_summary="Авторизация сотрудника",
        operation_description="Вводит телефон и пароль. Возвращает JWT-токены и информацию о сотруднике."
    )
    def post(self, request):
        serializer = EmployeeLoginSerializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']
            password = serializer.validated_data['password']
            employee = authenticate(request, phone=phone, password=password)

            if employee is not None:
                refresh = RefreshToken.for_user(employee)
                return Response({
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'employee_id': str(employee.id),
                    'vendor_id': employee.vendor.id,
                    'roles': list(employee.roles.values_list('code', flat=True)),
                })

            return Response({'detail': 'Неверный телефон или пароль'}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
####################

class CourierCarByVendorView(generics.ListAPIView):
    serializer_class = GetCourierCarSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        vendor_id = self.kwargs.get("vendor_id")
        if not vendor_id:
            raise ValidationError("vendor_id is required")
        return CourierCar.objects.filter(vendor_id=vendor_id)


class CourierCarCreateView(generics.CreateAPIView):
    queryset = CourierCar.objects.all()
    serializer_class = PostCourierCarSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        # можно потом добавить vendor и employee из request.user если надо
        serializer.save()


class CourierCarUpdateView(generics.UpdateAPIView):
    queryset = CourierCar.objects.all()
    serializer_class = PostCourierCarSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'


class CourierCarStatusUpdateView(generics.UpdateAPIView):
    queryset = CourierCar.objects.all()
    serializer_class = StatusCourierCarSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'


class CourierCarDetailView(generics.RetrieveAPIView):
    queryset = CourierCar.objects.all()
    serializer_class = GetCourierCarSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'


class CourierCarByEmployeeView(generics.ListAPIView):
    serializer_class = GetCourierCarSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        employee_id = self.kwargs.get("employee_id")
        if not employee_id:
            raise ValidationError("employee_id is required")
        return CourierCar.objects.filter(employee_id=employee_id)