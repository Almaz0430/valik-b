from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.core.validators import RegexValidator
from encrypted_model_fields.fields import EncryptedCharField
from django.utils import timezone
from django.contrib.auth.models import Group, Permission
import uuid

class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('The phone number must be set')
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.is_active = True
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)
        return self.create_user(phone, password, **extra_fields)


class Role(models.Model):
    ROLE_CHOICES = (
        (1, 'Бухгалтер'),
        (2, 'Оператор'),
        (3, 'Складовщик'),
        (4, 'Экспедитор'),
    )
    code = models.IntegerField(choices=ROLE_CHOICES, unique=True)

    def __str__(self):
        return dict(self.ROLE_CHOICES).get(self.code, str(self.code))


class Employee(AbstractBaseUser, PermissionsMixin):
    STATUS_ACTIVE = (
        (True, 'Активный'),
        (False, 'Неактивный')
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='employees')
    phone_regex = RegexValidator(regex=r'^7\d{10}$', message="Номер телефона должен быть в формате: '7XXXXXXXXXX'")
    phone = EncryptedCharField(validators=[phone_regex], max_length=11, unique=True)
    status = models.BooleanField(choices=STATUS_ACTIVE, default=True)
    first_name = EncryptedCharField(max_length=255, blank=True)
    last_name = EncryptedCharField(max_length=255, blank=True)
    roles = models.ManyToManyField(Role, related_name='employees', blank=True)

    otp_code = models.CharField(max_length=6, blank=True, null=True)
    otp_created = models.DateTimeField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    groups = models.ManyToManyField(
        Group,
        related_name='employee_groups',
        blank=True,
        help_text='Группы, к которым принадлежит пользователь.'
    )
    user_permissions = models.ManyToManyField(
        Permission,
        related_name='employee_permissions',
        blank=True,
        help_text='Права, назначенные пользователю.'
    )

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.phone
    

class CourierCar(models.Model):
    STATUS_CHOICES = (
        (1, 'Активный'),
        (2, 'Неактивный')
    )
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='courier_cars')
    car_model = models.CharField(max_length=100)
    car_number = models.CharField(max_length=20)
    status = models.IntegerField(choices=STATUS_CHOICES, default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.car_number