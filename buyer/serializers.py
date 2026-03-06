from rest_framework import serializers
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .models import *
from product.serializers import *
import requests


WAHA_CHECK_URL = "https://waha.duken.pro/api/contacts/check-exists"
WAHA_SEND_URL = "https://waha.duken.pro/api/sendText"
WAHA_SESSION = "default"


class BuyerRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Buyer
        fields = ['phone', 'password', 'name']

    def validate_phone(self, phone):
        # TODO: Включить проверку WhatsApp при релизе
        # response = requests.get(
        #     WAHA_CHECK_URL,
        #     params={"phone": phone, "session": WAHA_SESSION},
        #     timeout=5
        # )

        # if response.status_code != 200:
        #     raise ValidationError("Ошибка при проверке номера через WhatsApp")

        # data = response.json()
        # if not data.get("numberExists"):
        #     raise ValidationError("Введите номер телефона, зарегистрированный в WhatsApp")

        # self.chat_id = data.get("chatId")  # Пример: 77052285868@c.us
        return phone

    def create(self, validated_data):
        password = validated_data.pop('password')
        chat_id = getattr(self, 'chat_id', None)
        name = validated_data.get("name", "")

        if chat_id:
            validated_data['chatId'] = chat_id

        buyer = Buyer.objects.create_user(**validated_data)
        buyer.set_password(password)
        buyer.save()

        if chat_id:
            self.send_welcome_message(chat_id, name, buyer.phone, password)

        return buyer

    def send_welcome_message(self, chat_id, name, phone, password):
        try:
            greeting_name = name if name else "пользователь"
            message = (
                f"Уважаемый(ая) {name}!\n\n"
                f"Добро пожаловать на платформу Duken.pro 👋\n\n"
                f"Вы успешно зарегистрированы. Ниже указаны ваши данные для входа:\n\n"
                f"🔑 Логин: {phone}\n"
                f"🔐 Пароль: {password}\n\n"
                f"Пусть каждый заказ приносит вам прибыль и радость!\n"
                f"С уважением, команда Duken.pro 💼\n"
                f"-----------------------------------------------\n"
                f"Құрметті {name}!\n\n"
                f"Duken.pro платформасына қош келдіңіз 👋\n\n"
                f"Тіркелу сәтті өтті. Міне, сіздің кіру деректеріңіз:\n\n"
                f"🔑 Логин: {phone}\n"
                f"🔐 Құпия сөз: {password}\n\n"
                f"Әрбір тапсырысыңыз табысты болсын!\n"
                f"Ізгі тілекпен, Duken.pro командасы 💼"
            )

            payload = {
                "chatId": chat_id,
                "reply_to": None,
                "text": message,
                "linkPreview": True,
                "linkPreviewHighQuality": False,
                "session": WAHA_SESSION
            }

            response = requests.post(
                WAHA_SEND_URL,
                json=payload,
                timeout=5
            )
            response.raise_for_status()
        except Exception as e:
            print(f"Ошибка при отправке WhatsApp-сообщения: {e}")




class BuyerLoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        phone = data.get('phone')
        password = data.get('password')
        user = authenticate(request=self.context.get('request'), phone=phone, password=password)

        if user is None or not isinstance(user, Buyer):
            raise serializers.ValidationError('Неверные данные для входа')

        return {'user': user}


class BuyerTokenObtainSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)

    def validate(self, data):
        phone = data.get('phone')
        password = data.get('password')

        user = authenticate(request=self.context.get('request'), phone=phone, password=password)

        if user is None or not isinstance(user, Buyer):
            raise serializers.ValidationError('Неверный номер или пароль')

        refresh = RefreshToken.for_user(user)
        return {
            'id': str(user.id),
            'phone': user.phone,
            'name': user.name,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }


class BuyerProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Buyer
        fields = ('name', 'phone', 'avatar')

class BuyerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Buyer
        fields = ['id','name', 'phone', 'avatar']


class Buyer2Serializer(serializers.ModelSerializer):
    class Meta:
        model = Buyer
        fields = '__all__'


# class BuyerAddresSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Buyer
#         fields = ('city', 'address')


class PasswordResetRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(
        required=True,
        help_text="Номер телефона в формате 77XXXXXXXXX"
    )

    class Meta:
        ref_name = 'BuyerPasswordResetRequestSerializer'
    def validate_phone(self, value):
        if not value.isdigit() or len(value) != 11 or not value.startswith('7'):
            raise serializers.ValidationError("Неверный формат номера")

        from buyer.models import Buyer
        buyers = Buyer.objects.all()
        matched_buyer = next((b for b in buyers if b.phone == value), None)

        if not matched_buyer:
            raise serializers.ValidationError("Пользователь с таким номером не найден")

        # Сохраняем пользователя для reuse
        self.user = matched_buyer
        return value

class ShopPostSerializer(serializers.ModelSerializer):
    # buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())
    # city = serializers.PrimaryKeyRelatedField(queryset=product.City.objects.all())

    class Meta:
        model = Shop
        fields = '__all__'
        ref_name = 'ShopPostSerializer'

class ShopGetSerializer(serializers.ModelSerializer):
    buyer = BuyerSerializer(read_only=True)
    city = CitySerializer(read_only=True)
    district = DistrictSerializer(read_only=True)

    class Meta:
        model = Shop
        fields = '__all__'


class FirmPostSerializer(serializers.ModelSerializer):
    # buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())
    # shop = serializers.PrimaryKeyRelatedField(queryset=Shop.objects.all())

    class Meta:
        model = Firm
        fields = '__all__'

class FirmGetSerializer(serializers.ModelSerializer):
    buyer = BuyerSerializer(read_only=True)
    shop = ShopGetSerializer(read_only=True)
    city = serializers.StringRelatedField()

    class Meta:
        model = Firm
        fields = '__all__'


class BuyerChangePasswordSerializer(serializers.Serializer):
    buyer_id = serializers.IntegerField()
    old_password = serializers.CharField()
    new_password = serializers.CharField()