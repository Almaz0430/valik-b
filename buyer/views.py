from rest_framework import status, views, generics, permissions
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.generics import RetrieveAPIView, CreateAPIView
from drf_yasg.utils import swagger_auto_schema
from rest_framework.parsers import MultiPartParser, FormParser
from smtplib import SMTPException
from rest_framework.exceptions import ValidationError
from .models import Buyer
from sell.models import Order, SellProduct
from .serializers import *
from rest_framework.permissions import AllowAny
from django.core.mail import send_mail
from rest_framework.generics import UpdateAPIView
from rest_framework.views import APIView
import logging
import random
import string

WAHA_SEND_URL = "https://waha.duken.pro/api/sendText"
WAHA_SESSION = "default"


class BuyerRegistrationView(generics.CreateAPIView):
    serializer_class = BuyerRegistrationSerializer
    authentication_classes = []
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        responses={
            201: "Registration successful",
            400: "Invalid data",
            409: "Conflict - phone already exists"
        }
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            buyer = serializer.save()

            return Response({
                'id': str(buyer.id),
                'phone': buyer.phone,
                'chatId': buyer.chatId,
                'name': buyer.name,
            }, status=status.HTTP_201_CREATED)

        if 'phone' in serializer.errors:
            return Response(serializer.errors, status=status.HTTP_409_CONFLICT)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BuyerLoginView(views.APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=BuyerTokenObtainSerializer,
        responses={
            200: "Login successful",
            400: "Invalid credentials"
        }
    )
    def post(self, request, *args, **kwargs):
        serializer = BuyerTokenObtainSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            return Response(serializer.validated_data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BuyerProfileUpdateView(generics.UpdateAPIView):
    permission_classes = [AllowAny]
    serializer_class = BuyerProfileUpdateSerializer
    queryset = Buyer.objects.all()
    lookup_field = 'id'
    parser_classes = [MultiPartParser, FormParser]

    @swagger_auto_schema(
        responses={
            200: "Profile updated successfully",
            400: "Invalid data"
        }
    )
    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        buyer = self.get_object()
        return response

class BuyerLogoutView(views.APIView):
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


class BuyerDetailView(RetrieveAPIView):
    queryset = Buyer.objects.all()
    serializer_class = Buyer2Serializer
    # permission_classes = [IsAuthenticated]
    permission_classes = [AllowAny]
    lookup_field = 'id'


class BuyerListView(generics.ListAPIView):
    queryset = Buyer.objects.all()
    serializer_class = Buyer2Serializer
    permission_classes = [AllowAny]


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer

    @swagger_auto_schema(request_body=PasswordResetRequestSerializer)
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']

            try:
                user = serializer.user
                name = user.name or "пользователь"
                chat_id = user.chatId

                if not chat_id:
                    return Response({"error": "Не найден chatId для этого пользователя"}, status=400)

                # Генерация временного пароля
                temp_password = ''.join(random.choices(string.digits, k=6))


                # Сохраняем новый пароль
                user.set_password(temp_password)
                user.save()

                # WhatsApp текст
                message = (
                    f"Уважаемый(ая) {name}!\n\n"
                    f"Вы запросили восстановление пароля на платформе Duken.pro.\n\n"
                    f"Ваш новый временный пароль: {temp_password}\n\n"
                    f"Пожалуйста, войдите в систему и смените его в настройках.\n"
                    f"С заботой, команда Duken.pro\n"
                    f"------------------------------------------\n"
                    f"Құрметті {name}!\n\n"
                    f"Сіз Duken.pro платформасындағы құпия сөзді қалпына келтіруге сұраныс жібердіңіз.\n\n"
                    f"Жаңа уақытша құпия сөзіңіз: {temp_password}\n\n"
                    f"Жүйеге кіріп, оны параметрлерде ауыстыруыңызды сұраймыз.\n"
                    f"Құрметпен, Duken.pro командасы"
                )

                # Отправка сообщения
                response = requests.post(
                    WAHA_SEND_URL,
                    json={
                        "chatId": chat_id,
                        "reply_to": None,
                        "text": message,
                        "linkPreview": False,
                        "linkPreviewHighQuality": False,
                        "session": WAHA_SESSION
                    },
                    timeout=5
                )
                response.raise_for_status()

                return Response({"message": "Временный пароль отправлен через WhatsApp."}, status=200)

            except Buyer.DoesNotExist:
                return Response({"error": "Пользователь с таким номером не найден."}, status=404)
            except Exception as e:
                print(f"Ошибка при отправке WhatsApp-сообщения: {e}")
                return Response({"error": "Ошибка при отправке сообщения."}, status=500)

        return Response(serializer.errors, status=400)
    
class BuyerDetailByPhoneView(generics.RetrieveAPIView):
    queryset = Buyer.objects.all()
    serializer_class = BuyerSerializer
    permission_classes = [AllowAny]
    lookup_field = 'phone' 


class ShopPostView(CreateAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopPostSerializer
    permission_classes = [AllowAny]


class ShopGetView(generics.RetrieveAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopGetSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class FirmPostView(CreateAPIView):
    queryset = Firm.objects.all()
    serializer_class = FirmPostSerializer
    permission_classes = [AllowAny]

class FirmGetView(generics.RetrieveAPIView):
    queryset = Firm.objects.all()
    serializer_class = FirmGetSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'


class ShopUpdateView(UpdateAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopPostSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class FirmUpdateView(UpdateAPIView):
    queryset = Firm.objects.all()
    serializer_class = FirmPostSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class ShopListByBuyerView(generics.ListAPIView):
    serializer_class = ShopGetSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        buyer_id = self.kwargs.get('buyer_id')
        return Shop.objects.filter(buyer_id=buyer_id)
    

class FirmListByBuyerView(generics.ListAPIView):
    serializer_class = FirmGetSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        buyer_id = self.kwargs.get('buyer_id')
        return Firm.objects.filter(buyer_id=buyer_id)
    
class FirmListByShopView(generics.ListAPIView):
    serializer_class = FirmGetSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        shop_id = self.kwargs.get('shop_id')
        return Firm.objects.filter(shop_id=shop_id)
    
class BuyerMainDashboardView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, buyer_id):
        if not buyer_id:
            raise ValidationError("buyer_id обязателен")

        shop_count = Shop.objects.filter(buyer_id=buyer_id).count()
        firm_count = Firm.objects.filter(buyer_id=buyer_id).count()
        cart_count = SellProduct.objects.filter(buyer_id=buyer_id, sign=True).count()
        order_count = Order.objects.filter(buyer_id=buyer_id, order_status__in=[1, 2]).count()

        return Response({
            "shop_count": shop_count,
            "firm_count": firm_count,
            "cart_count": cart_count,
            "order_count": order_count
        })
    

class BuyerChangePasswordView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(request_body=BuyerChangePasswordSerializer)
    def post(self, request):
        buyer_id = request.data.get("buyer_id")
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not buyer_id or not old_password or not new_password:
            return Response({"detail": "buyer_id, old_password и new_password обязательны"}, status=400)

        buyer = Buyer.objects.filter(id=buyer_id).first()
        if not buyer:
            return Response({"detail": "Покупатель не найден"}, status=404)

        if not buyer.check_password(old_password):
            return Response({"detail": "Неверный старый пароль"}, status=400)

        buyer.set_password(new_password)
        buyer.save()

        return Response({"detail": "Пароль успешно обновлён"})