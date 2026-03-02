from django.contrib.auth.backends import BaseBackend
from .models import Employee

class EmployeeBackend(BaseBackend):
    def authenticate(self, request, phone=None, password=None, **kwargs):
        try:
            employee = Employee.objects.get(phone=phone)
            if employee.check_password(password) and self.user_can_authenticate(employee):
                return employee
        except Employee.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return Employee.objects.get(pk=user_id)
        except (Employee.DoesNotExist, ValueError, TypeError):
            return None

    def user_can_authenticate(self, user):
        return user.is_active and user.status