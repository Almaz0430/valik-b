from rest_framework import serializers
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .models import *
from django.core.mail import get_connection, send_mail, EmailMessage, BadHeaderError
from rest_framework import serializers


class VendorRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Vendor
        fields = ('email', 'password', 'iin', 'name', 'phone', 'city', 'address')

    def create(self, validated_data):
        # Создание пользователя с хешированием пароля
        client = Vendor.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            iin=validated_data['iin'],
            name=validated_data['name'],
            phone=validated_data['phone'],
            city=validated_data['city'],
            address=validated_data.get('address', '')

        )

        # Отправка приветственного письма
        subject = 'Добро пожаловать в экосистему Duken.pro — вместе растём!'
        message = (
            f"Уважаемый партнёр,\n\n"
            f"Благодарим за регистрацию на Duken.pro!\n"
            f"Теперь ваши товары смогут увидеть и заказать магазины по всей стране.\n\n"
            f"Что вас ждёт:\n"
            f"• Простая загрузка товаров\n"
            f"• Удобное управление заказами\n"
            f"• Продвижение и акции для покупателей\n\n"
            f"Ваша продукция — наша забота 💼\n"
            f"Команда Duken.pro"
            )
        connection = get_connection()  # Используйте настройки по умолчанию

        try:
            email = EmailMessage(
                subject,
                message,
                'noreply@imai.run',
                [client.email],
                connection=connection
            )
            email.send()
        except BadHeaderError:
            print("Invalid header found.")
        except Exception as e:
            print(f"Error sending email: {e}")

        return client


class VendorLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        email = data.get('email')
        password = data.get('password')
        user = authenticate(email=email, password=password)

        if user is None or not isinstance(user, Vendor):
            print(f"Failed to authenticate user with email: {email}")
            raise serializers.ValidationError('Invalid credentials')

        return {
            'user': user,
        }


class VendorTokenObtainSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)

    def validate(self, data):
        email = data.get('email')
        password = data.get('password')
        user = authenticate(email=email, password=password)

        if user is None or not isinstance(user, Vendor):
            print(f"Failed to authenticate user with email: {email}")
            raise serializers.ValidationError('Invalid credentials')

        refresh = RefreshToken.for_user(user)
        return {
            'id': str(user.id),
            'email': user.email,
            'name': user.name,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }


class VendorProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ['iin', 'name', 'phone', 'logo']

class VendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ['id', 'iin', 'name', 'phone', 'logo']


class Vendor2Serializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = '__all__'


class VendorAddresSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ('city', 'address')


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    class Meta:
        ref_name = 'VendorPasswordResetRequestSerializer'

class MinOrderAmoutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ('id', 'minimum_order_amount')

class VendorChangePasswordSerializer(serializers.Serializer):
    vendor_id = serializers.IntegerField()
    old_password = serializers.CharField()
    new_password = serializers.CharField()