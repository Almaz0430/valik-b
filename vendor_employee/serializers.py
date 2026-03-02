from rest_framework import serializers
from .models import *
from vendor.models import Vendor
from django.contrib.auth import get_user_model
from django.utils import timezone
import random
import requests
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

SEND_SMS_URL = "https://7105.api.greenapi.com/waInstance7105220242/sendMessage/21fe3ac82ecf401baf90fdd4eab662033cc8dc99afa3473188"


def generate_one_time_password():
    return str(random.randint(100000, 999999))


def send_password_via_whatsapp(phone, password):
    chat_id = f"{phone}@c.us"
    message = f"Ваш код подтверждения: {password}"
    payload = {"chatId": chat_id, "message": message}
    headers = {'Content-Type': 'application/json'}
    try:
        response = requests.post(SEND_SMS_URL, json=payload, headers=headers)
        response.raise_for_status()
    except Exception as e:
        print(f"Ошибка при отправке WhatsApp сообщения: {e}")


class EmployeeCreateSerializer(serializers.ModelSerializer):
    roles = serializers.PrimaryKeyRelatedField(queryset=Role.objects.all(), many=True)
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Employee
        fields = ('vendor', 'phone', 'first_name', 'last_name', 'roles', 'password')
        read_only_fields = ('password',)

    def create(self, validated_data):
        roles = validated_data.pop('roles', [])
        password = generate_one_time_password()
        employee = Employee.objects.create_user(password=password, **validated_data)
        employee.roles.set(roles)
        send_password_via_whatsapp(employee.phone, password)
        return employee


class OTPRequestSerializer(serializers.Serializer):
    phone = serializers.CharField()

    def validate_phone(self, value):
        if not Employee.objects.filter(phone=value).exists():
            raise serializers.ValidationError("Сотрудник с таким номером не найден")
        return value

    def save(self):
        phone = self.validated_data['phone']
        employee = Employee.objects.get(phone=phone)
        otp = generate_one_time_password()
        employee.otp_code = otp
        employee.otp_created = timezone.now()
        employee.save()
        send_password_via_whatsapp(phone, otp)
        return otp


class OTPVerifySerializer(serializers.Serializer):
    phone = serializers.CharField()
    code = serializers.CharField(max_length=6)

    def validate(self, attrs):
        phone = attrs.get("phone")
        code = attrs.get("code")
        try:
            employee = Employee.objects.get(phone=phone)
        except Employee.DoesNotExist:
            raise serializers.ValidationError("Неверный номер телефона")

        if not employee.otp_code or employee.otp_code != code:
            raise serializers.ValidationError("Неверный код")

        if (timezone.now() - employee.otp_created).total_seconds() > 300:
            raise serializers.ValidationError("Код истёк. Запросите новый.")

        employee.otp_code = None
        employee.otp_created = None
        employee.save()

        refresh = RefreshToken.for_user(employee)
        return {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'employee_id': str(employee.id),
            'first_name': employee.first_name,
            'last_name': employee.last_name,
        }
    

class EmployeeListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ['id', 'phone', 'first_name', 'last_name', 'status', 'roles']


class EmployeeStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ['status']

class EmployeeVendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = '__all__'

class EmployeeLoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField()

class PostCourierCarSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    class Meta:
        model = CourierCar
        fields = '__all__'

class GetCourierCarSerializer(serializers.ModelSerializer):
    employee = EmployeeListSerializer(read_only=True)
    class Meta:
        model = CourierCar
        fields = '__all__'

class StatusCourierCarSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourierCar
        fields = ['id', 'status']