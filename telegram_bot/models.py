from django.db import models
from django.contrib.auth import get_user_model
from buyer.models import Buyer
from vendor.models import Vendor

User = get_user_model()

class TelegramSession(models.Model):
    """Модель для хранения сессий Telegram пользователей"""
    telegram_id = models.BigIntegerField(unique=True)
    # Поля для разных типов пользователей
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, null=True, blank=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, null=True, blank=True)
    # Для менеджеров/администраторов используем User модель
    admin_user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    role = models.CharField(max_length=20, choices=[
        ('client', 'Client'),
        ('admin', 'Admin'),
        ('vendor', 'Vendor'),
    ], null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'telegram_sessions'
        verbose_name = 'Telegram сессия'
        verbose_name_plural = 'Telegram сессии'
    
    @property
    def user(self):
        """Возвращает пользователя в зависимости от роли"""
        if self.role == 'client':
            return self.buyer
        elif self.role == 'vendor':
            return self.vendor
        elif self.role == 'admin':
            return self.admin_user
        return None

class TelegramAuthState(models.Model):
    """Модель для хранения состояний авторизации"""
    telegram_id = models.BigIntegerField()
    state = models.CharField(max_length=50)
    data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        db_table = 'telegram_auth_states'
        verbose_name = 'Состояние авторизации'
        verbose_name_plural = 'Состояния авторизации'

# Расширяем существующие модели для поддержки telegram_id
# Для Buyer модели
try:
    from django.db import connection
    if connection.introspection.table_names():
        Buyer.add_to_class('telegram_id', models.CharField(max_length=50, null=True, blank=True))
except:
    pass

# Для Vendor модели  
try:
    Vendor.add_to_class('telegram_id', models.CharField(max_length=50, null=True, blank=True))
except:
    pass

# Для User модели (менеджеры)
try:
    User.add_to_class('telegram_id', models.CharField(max_length=50, null=True, blank=True))
except:
    pass
