from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.core.validators import RegexValidator
from encrypted_model_fields.fields import EncryptedCharField

import random


def generate_unique_id():
    while True:
        new_id = random.randint(1000000, 9999999)  # Генерируем 7-значное число
        if not Buyer.objects.filter(id=new_id).exists():
            return new_id


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('Номер телефона обязателен')
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        return self.create_user(phone, password, **extra_fields)


class Buyer(AbstractBaseUser, PermissionsMixin):

    id = models.BigIntegerField(primary_key=True, unique=True, default=generate_unique_id, editable=False)
    name = EncryptedCharField(max_length=30, blank=True)
    phone_regex = RegexValidator(
        # regex=r'^7\d{10}$',
        # message="Номер телефона должен быть в формате: '7XXXXXXXXXX' (11 цифр)."
        regex=r'^\d{10,15}$',
        message="Номер телефона должен содержать от 10 до 15 цифр."
    )
    # phone = EncryptedCharField(validators=[phone_regex], max_length=11, blank=True)
    phone = EncryptedCharField(validators=[phone_regex], max_length=15, blank=True)
    avatar = models.ImageField(upload_to='buyer_avatars/', blank=True, null=True)
    chatId = EncryptedCharField(max_length=30, blank=True, null=True, help_text='Идентификатор чата в whatsapp')
    email = EncryptedCharField(max_length=255, blank=True, null=True, unique=True, help_text='Электронная почта покупателя')
    
    ###
    telegram_id = models.CharField(max_length=50, blank=True, null=True, help_text='Идентификатор Telegram пользователя')

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    groups = models.ManyToManyField(
        'auth.Group',
        related_name='buyer_user_set',
        blank=True,
        help_text='The groups this user belongs to.'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='buyer_user_set',
        blank=True,
        help_text='Specific permissions for this user.'
    )

    objects = UserManager()

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.phone
    

class Shop(models.Model):
    name = models.CharField(max_length=255)
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name='shops')

    phone_regex = RegexValidator(
        regex=r'^7\d{10}$',
        message="Номер телефона должен быть в формате: '7XXXXXXXXXX' (11 цифр)."
    )
    phone = EncryptedCharField(validators=[phone_regex], max_length=11, blank=True, null=True)

    city = models.ForeignKey('product.City', on_delete=models.PROTECT, null=True, blank=True, related_name='buyer')
    district = models.ForeignKey('product.District', on_delete=models.PROTECT, null=True, blank=True, related_name='buyer')
    address = EncryptedCharField(max_length=255, blank=True, null=True)

    map = models.URLField(max_length=255, null=True, blank=True, verbose_name='Ссылка на 2gis')
    
    def __str__(self):
        return self.name

class Firm(models.Model):
    name = models.CharField(max_length=255)
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name='firms')
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='firms')
    phone_regex = RegexValidator(
        regex=r'^7\d{10}$',
        message="Номер телефона должен быть в формате: '7XXXXXXXXXX' (11 цифр)."
    )
    phone = EncryptedCharField(validators=[phone_regex], max_length=11, blank=True)
    # address

    city = models.ForeignKey('product.City', on_delete=models.PROTECT, null=True, blank=True, related_name='firm')
    address = EncryptedCharField(max_length=255, blank=True, null=True)

    map = models.URLField(max_length=255, null=True, blank=True, verbose_name='Ссылка на 2gis')

    # Банковские реквизиты

    inn = EncryptedCharField(max_length=12, blank=True)
    iik = EncryptedCharField(max_length=20, blank=True)
    bik = EncryptedCharField(max_length=20, blank=True)
    bank_name = EncryptedCharField(max_length=255, blank=True)
    kbe = EncryptedCharField(max_length=3, blank=True)


    
    def __str__(self):
        return self.name