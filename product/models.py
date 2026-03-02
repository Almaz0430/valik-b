from django.db import models
import random
from decimal import Decimal
from django.db import IntegrityError
from django.core.exceptions import ValidationError
from datetime import date
from dirtyfields import DirtyFieldsMixin


class Country(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class City(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name
    
class District(models.Model):
    name = models.CharField(max_length=100)
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name='districts')

    def __str__(self):
        return self.name
    
class DayOfWeek(models.Model):
    DAYS_OF_WEEK = (
        (1, 'Пн'),
        (2, 'Вт'),
        (3, 'Ср'),
        (4, 'Чт'),
        (5, 'Пт'),
        (6, 'Сб'),
        (7, 'Вс')
    )
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK, unique=True)

    def __str__(self):
        return dict(self.DAYS_OF_WEEK).get(self.day_of_week, str(self.day_of_week))
    
class DeliveryDay(models.Model):
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='delivery_days')
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='delivery_days')
    day_of_week = models.ManyToManyField(DayOfWeek, related_name='delivery_days', blank=True)

    def __str__(self):
        if self.pk:
            days = ", ".join([str(d) for d in self.day_of_week.all()])
        else:
            days = "—"
        return f"{days} - {self.vendor.name} ({self.district.name})"

class Category(models.Model):
    name = models.CharField(max_length=100)
    def __str__(self):
        return self.name

class SubCategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='sub_category')
    name = models.CharField(max_length=100)
    def __str__(self):
        return self.name

def generate_unique_opt_bar_code():
    while True:
        bar_code = random.randint(100000000000000, 999999999999999)
        if not OPTProduct.objects.filter(bar_code=bar_code).exists():  # Исправлено
            return bar_code

class OPTProduct(models.Model):
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='products')
    sub_category = models.ForeignKey(SubCategory, on_delete=models.CASCADE, null=True, related_name='products')
    bar_code = models.CharField(max_length=15, default='', null=True)
    name = models.CharField(max_length=100)
    description = models.TextField(null=True)
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    roz_cof = models.PositiveIntegerField(default=1)
    active = models.BooleanField(default=True)
    country = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    

    def __str__(self):
        return self.name
    
class ProductRegionSettings(models.Model):
    product = models.ForeignKey(OPTProduct, on_delete=models.CASCADE, related_name='region_settings')
    city = models.ForeignKey(City, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    price_shop = models.DecimalField(max_digits=10, decimal_places=2)
    commission = models.DecimalField(max_digits=10, decimal_places=2)
    measurement_type = models.CharField(max_length=10, null=True)
    quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    min_order_amount_for_gift = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_gift_product = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('product', 'city')

    def save(self, *args, **kwargs):
        if self.price < 0:
            raise ValidationError("Цена не может быть отрицательной")
        self.commission = round(self.price * Decimal('0.05'))
        self.price_shop = self.price + self.commission
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} [{self.city.name}]"

class GiftConditionGroup(models.Model):
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='gift_condition_groups')
    city = models.ForeignKey('product.City', on_delete=models.CASCADE, related_name='gift_condition_groups')
    gift_product = models.ForeignKey(OPTProduct, on_delete=models.CASCADE, related_name='gift_condition_groups')
    start_date = models.DateField(null=True, blank=True)
    finish_date = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('vendor', 'city', 'gift_product')

    def update_active_by_date(self):
        today = date.today()
        is_active = True

        if self.start_date and self.start_date > today:
            is_active = False
        elif self.finish_date and self.finish_date < today:
            is_active = False

        # Обновим, если статус поменялся
        if self.active != is_active:
            self.active = is_active
            self.save(update_fields=['active'])

        # Синхронизация статуса подарка
        ProductRegionSettings.objects.filter(product=self.gift_product, city=self.city).update(is_gift_product=self.active)

    def __str__(self):
        return f"[{self.city.name}] {self.gift_product.name}"


# ✅ Условия внутри группы
class GiftCondition(models.Model):
    group = models.ForeignKey(GiftConditionGroup, on_delete=models.CASCADE, related_name='conditions', null=True)
    required_product = models.ForeignKey(OPTProduct, on_delete=models.CASCADE, related_name='required_for_gift')
    required_quantity = models.PositiveIntegerField(default=1)
    active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('group', 'required_product')

    def __str__(self):
        if self.group and self.group.gift_product and self.group.city:
            return f"{self.required_quantity} x {self.required_product.name} → {self.group.gift_product.name} [{self.group.city.name}]"
        return f"{self.required_quantity} x {self.required_product.name} → (Без группы)"
    

class GiftConditionLog(models.Model):
    group = models.ForeignKey('GiftConditionGroup', on_delete=models.CASCADE)
    was_active = models.BooleanField()
    now_active = models.BooleanField()
    changed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.changed_at}] {self.group} from {self.was_active} to {self.now_active}"