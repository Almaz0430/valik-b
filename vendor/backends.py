from django.contrib.auth.backends import BaseBackend
from .models import *

class VendorBackend(BaseBackend):
    def authenticate(self, request, email=None, password=None, **kwargs):
        try:
            client = Vendor.objects.get(email=email)
            if client.check_password(password) and self.user_can_authenticate(client):
                return client
        except Vendor.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return Vendor.objects.get(pk=user_id)
        except (Vendor.DoesNotExist, ValueError, TypeError):
            return None


    def user_can_authenticate(self, user):
        return user.is_active