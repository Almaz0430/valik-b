from django.contrib.auth.backends import BaseBackend
from .models import *

class BuyerBackend(BaseBackend):
    def authenticate(self, request, phone=None, password=None, **kwargs):
        # Перебираем всех пользователей, так как EncryptedCharField не позволяет делать прямой фильтр
        for user in Buyer.objects.all():
            if user.phone == phone:
                if user.check_password(password) and self.user_can_authenticate(user):
                    return user
        return None

    def get_user(self, user_id):
        try:
            return Buyer.objects.get(pk=user_id)
        except (Buyer.DoesNotExist, ValueError, TypeError):
            return None

    def user_can_authenticate(self, user):
        return user.is_active