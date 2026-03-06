from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.core.validators import RegexValidator
from encrypted_model_fields.fields import EncryptedCharField

import random


def generate_unique_id():
    while True:
        new_id = random.randint(1000000, 9999999)  # Генерируем 7-значное число
        if not Vendor.objects.filter(id=new_id).exists():
            return new_id


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.is_active = True
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)
        return self.create_user(email, password, **extra_fields)


class Vendor(AbstractBaseUser, PermissionsMixin):
    id = models.BigIntegerField(primary_key=True, unique=True, default=generate_unique_id, editable=False)
    email = models.EmailField(max_length=255, unique=True)

    iin = EncryptedCharField(max_length=12, blank=True)
    name = EncryptedCharField(max_length=255, blank=True)
    phone_regex = RegexValidator(
        # regex=r'^7\d{10}$',
        # message="Номер телефона должен быть в формате: '7XXXXXXXXXX' (11 цифр)."
        regex=r'^\d{10,15}$',
        message="Номер телефона должен содержать от 10 до 15 цифр."
    )
    # phone = EncryptedCharField(validators=[phone_regex], max_length=11, blank=True)
    phone = EncryptedCharField(validators=[phone_regex], max_length=15, blank=True)
    discount_percent = models.PositiveIntegerField(null=True, blank=True)  # Новое поле
    logo = models.ImageField(upload_to='vendor_logos/', blank=True, null=True)

    # address

    city = models.ForeignKey('product.City', on_delete=models.PROTECT, null=True, blank=True, related_name='vendor')
    address = EncryptedCharField(max_length=255, blank=True, null=True)

    minimum_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    ###
    telegram_id = models.CharField(max_length=50, blank=True, null=True, help_text='Идентификатор Telegram пользователя')

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    groups = models.ManyToManyField(
        'auth.Group',
        related_name='vendor_user_set',
        blank=True,
        help_text='The groups this user belongs to.'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='vendor_user_set',
        blank=True,
        help_text='Specific permissions for this user.'
    )

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email
