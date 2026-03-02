from rest_framework import status, views, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.generics import RetrieveAPIView
from drf_yasg.utils import swagger_auto_schema
from rest_framework.exceptions import ValidationError
from .models import Vendor
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import *
from rest_framework.permissions import AllowAny
from django.core.mail import send_mail
from rest_framework.generics import UpdateAPIView
from rest_framework.views import APIView
from product.models import OPTProduct 
from sell.models import Order 
from drf_yasg import openapi
import logging
import random
import string
from datetime import date, timedelta
from django.db.models import Sum
from rest_framework.exceptions import ValidationError


class VendorRegistrationView(generics.CreateAPIView):
    serializer_class = VendorRegistrationSerializer
    authentication_classes = []  # Убираем аутентификацию для регистрации
    permission_classes = []  # Убираем все разрешения для регистрации

    @swagger_auto_schema(
        responses={
            201: "Registration successful",
            409: "Conflict - email already exists",
            400: "Invalid data"
        }
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            buyer = serializer.save()
            # Попытка отправить письмо с данными для входа
            subject = 'Добро пожаловать на платформу Duken.pro!'

            message = f"""
            Уважаемый(ая) партнёр!

            🎉 Поздравляем с регистрацией на платформе Duken.pro!

            Теперь вы можете выкладывать свои товары, получать заказы от магазинов и масштабировать свой бизнес в удобном цифровом формате.

            🔑 Логин: {buyer.email}  
            🔐 Пароль: {request.data["password"]}

            Мы всегда рядом, если нужна помощь или поддержка.

            С уважением, команда Duken.pro 💼
            -----------------------------------------------

            Құрметті серіктес!

            🎉 Duken.pro платформасына тіркелуіңізбен құттықтаймыз!

            Енді сіз өз тауарларыңызды орналастырып, дүкендерден тапсырыстар қабылдап, бизнесіңізді цифрлық форматта дамыта аласыз.

            🔑 Логин: {buyer.email}  
            🔐 Құпия сөз: {request.data["password"]}

            Сұрақтарыңыз болса — біз әрдайым байланыстамыз.

            Құрметпен, Duken.pro командасы 💼
            """
            from_email = 'noreply@imai.run'  # Укажите ваш адрес отправителя
            recipient_list = [buyer.email]
            send_mail(subject, message, from_email, recipient_list)

            return Response({
                'id': str(buyer.id),
                'email': buyer.email,
                'iin': buyer.iin,
                'phone': buyer.phone
            }, status=status.HTTP_201_CREATED)

        if 'email' in serializer.errors:
            return Response(serializer.errors, status=status.HTTP_409_CONFLICT)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VendorLoginView(views.APIView):
    authentication_classes = []
    permission_classes = []

    @swagger_auto_schema(
        request_body=VendorTokenObtainSerializer,
        responses={
            200: "Login successful",
            400: "Invalid credentials"
        }
    )
    def post(self, request, *args, **kwargs):
        serializer = VendorTokenObtainSerializer(data=request.data)
        if serializer.is_valid():
            return Response(serializer.validated_data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VendorProfileUpdateView(generics.UpdateAPIView):
    permission_classes = [AllowAny]
    serializer_class = VendorProfileUpdateSerializer
    queryset = Vendor.objects.all()
    lookup_field = 'id'
    parser_classes = [MultiPartParser, FormParser]

    @swagger_auto_schema(
        responses={
            200: "Profile updated successfully",
            400: "Invalid data"
        }
    )
    def update(self, request, *args, **kwargs):
        # Call the parent update method
        response = super().update(request, *args, **kwargs)

        # Retrieve the updated client instance
        buyer = self.get_object()

        # Check if the necessary fields are present

        return response

class VendorLogoutView(views.APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={
            205: "Logout successful",
            400: "Invalid request"
        }
    )
    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"detail": "Logout successful"}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class VendorDetailView(RetrieveAPIView):
    queryset = Vendor.objects.all()
    serializer_class = Vendor2Serializer
    # permission_classes = [IsAuthenticated]
    permission_classes = [AllowAny]
    lookup_field = 'id'


class VendorListView(generics.ListAPIView):
    queryset = Vendor.objects.all()
    serializer_class = Vendor2Serializer
    permission_classes = [AllowAny]


class VendorAddresUpdateView(UpdateAPIView):
    queryset = Vendor.objects.all()
    serializer_class = VendorAddresSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer

    @swagger_auto_schema(request_body=PasswordResetRequestSerializer)
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            try:
                user = Vendor.objects.get(email=email)

                # Генерация временного пароля
                temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))

                # Установка временного пароля
                user.set_password(temp_password)
                user.save()

                # Отправка временного пароля на email
                send_mail(
                    'Password Reset Request',
                    f'Ваш временный пароль для входа: {temp_password}',
                    'noreply@imai.run',
                    [email],
                    fail_silently=False,
                )
                return Response({"message": "Временный пароль отправлен на указанный email."},
                                status=status.HTTP_200_OK)
            except Vendor.DoesNotExist:
                return Response({"error": "Пользователь с таким email не найден."}, status=status.HTTP_404_NOT_FOUND)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class MinOrderAmountUpdateView(generics.UpdateAPIView):
    queryset = Vendor.objects.all()
    permission_classes = [AllowAny]
    serializer_class = MinOrderAmoutSerializer
    lookup_field = 'id'

class VendorStatsView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'vendor_id', openapi.IN_QUERY,
                description="ID продавца (vendor)",
                type=openapi.TYPE_INTEGER,
                required=True
            )
        ],
        operation_summary="Недельная выручка + статистика продавца",
        operation_description=(
            "Считает суммы total_amount и total_amount_shop по заказам со статусом 'Получено' (order_status=3), "
            "а также возвращает количество продуктов и новых заказов по vendor_id"
        )
    )
    def get(self, request):
        vendor_id = request.query_params.get("vendor_id")
        if not vendor_id:
            raise ValidationError("vendor_id обязателен")

        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)

        orders = Order.objects.filter(
            created_at__date__range=(start_of_week, end_of_week),
            order_status=3,
            vendor_id=vendor_id
        )

        totals = orders.aggregate(
            total_shop=Sum("total_amount_shop"),
            total=Sum("total_amount")
        )

        return Response({
            "week": f"{start_of_week} - {end_of_week}",
            "vendor_id": vendor_id,
            "total_amount": totals['total'] or 0,
            "product_count": OPTProduct.objects.filter(vendor_id=vendor_id).count(),
            "new_orders_count": Order.objects.filter(vendor_id=vendor_id, order_status=1).count()
        })
    

class VendorChangePasswordView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(request_body=VendorChangePasswordSerializer)
    def post(self, request):
        vendor_id = request.data.get("vendor_id")
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not vendor_id or not old_password or not new_password:
            return Response({"detail": "vendor_id, old_password и new_password обязательны"}, status=400)

        vendor = Vendor.objects.filter(id=vendor_id).first()
        if not vendor:
            return Response({"detail": "Продавец не найден"}, status=404)

        if not vendor.check_password(old_password):
            return Response({"detail": "Неверный старый пароль"}, status=400)

        vendor.set_password(new_password)
        vendor.save()

        return Response({"detail": "Пароль успешно обновлён"})