from django.db import models
from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from vendor_employee.models import *
from product.models import *
import random


class SellProduct(models.Model):
    SIGN_CHOICES = (
        (True, 'Корзина'),
        (False, 'Заказ'),
    )
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='sell_product')
    buyer = models.ForeignKey('buyer.Buyer', on_delete=models.CASCADE, related_name='sell_product')
    product_original = models.ForeignKey('product.OPTProduct', on_delete=models.CASCADE, related_name='sell_product')
    region_settings = models.ForeignKey('product.ProductRegionSettings', on_delete=models.CASCADE, related_name='sell_product', null=True)
    sign = models.BooleanField(default=True, choices=SIGN_CHOICES)
    is_manual_gift = models.BooleanField(default=False)


    quantity = models.PositiveIntegerField(default=0)
    return_quantity = models.PositiveIntegerField(default=0)
    sell_quantity = models.PositiveIntegerField(default=0, editable=False)

    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    price_shop = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)

    purchase_amount_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    return_amount_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    sell_amount_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)

    purchase_amount_price_shop = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    return_amount_price_shop = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    sell_amount_price_shop = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    
    purchase_amount_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    return_amount_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    sell_amount_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    def save(self, *args, **kwargs):
        # Устанавливаем vendor из product_original
        if not self.vendor_id and self.product_original:
            self.vendor = self.product_original.vendor

        setting = self.region_settings

        if not setting:
            raise ValidationError("Не переданы настройки региона для продукта")

        # Определяем — это подарок или нет (по настройке)
        is_gift = self._state.adding and setting.is_gift_product and self.price == 0

        # Устанавливаем цены только если не подарок
        if self._state.adding and not is_gift:
            self.price = setting.price
            self.price_shop = setting.price_shop
            self.commission = setting.commission

        self.sell_quantity = self.quantity - self.return_quantity

        self.purchase_amount_price = self.price * self.quantity
        self.return_amount_price = self.price * self.return_quantity
        self.sell_amount_price = self.price * self.sell_quantity

        self.purchase_amount_price_shop = self.price_shop * self.quantity
        self.return_amount_price_shop = self.price_shop * self.return_quantity
        self.sell_amount_price_shop = self.price_shop * self.sell_quantity

        self.purchase_amount_commission = self.commission * self.quantity
        self.return_amount_commission = self.commission * self.return_quantity
        self.sell_amount_commission = self.commission * self.sell_quantity

        super().save(*args, **kwargs)

    
def generate_unique_id():
    while True:
        new_id = random.randint(10000000, 99999999)  # Генерируем 8-значное число
        if not Order.objects.filter(id=new_id).exists():
            return new_id
        

class Order(models.Model):
    PAYMENT_TYPE_CHOICES = (
        (1, 'При получении'),
        (2, 'Банковский перевод'),
        (3, 'Консигнация'),
    )
    PAYMENT_STATUS_CHOICES = (
        (1, 'Ожидает оплату'),
        (2, 'Оплачено'),
    )
    ORDER_STATUS_CHOICES = (
        (1, 'Заказано'),
        (2, 'Доставка'),
        (3, 'Получено'),
        (4, 'Отменено'),
        (5, 'Возврат'), #на вопросе
    )
    id = models.BigIntegerField(primary_key=True, unique=True, default=generate_unique_id, editable=False)
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='order')
    buyer = models.ForeignKey('buyer.Buyer', on_delete=models.CASCADE, related_name='order')
    shop = models.ForeignKey('buyer.Shop', on_delete=models.CASCADE, related_name='order', null=True)
    firm = models.ForeignKey('buyer.Firm', on_delete=models.CASCADE, related_name='order', null=True)  
    sell_product = models.ManyToManyField(SellProduct, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    total_amount_shop = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    total_amount_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    payment_type = models.PositiveIntegerField(choices=PAYMENT_TYPE_CHOICES, default=1)
    payment_status = models.PositiveIntegerField(choices=PAYMENT_STATUS_CHOICES, default=1)
    order_status = models.PositiveIntegerField(choices=ORDER_STATUS_CHOICES, default=1)
    delevery_date = models.DateField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    citi = models.ForeignKey('product.City', on_delete=models.CASCADE, related_name='order', null=True)

    discount_percent = models.PositiveIntegerField(null=True, blank=True)  # Новое поле

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)  # сначала сохраняем, чтобы получить ID (если нужен для m2m)

        # Пересчёт итогов
        total = 0
        total_shop = 0
        total_commission = 0

        for sell in self.sell_product.all():
            total += sell.purchase_amount_price
            total_shop += sell.purchase_amount_price_shop
            total_commission += sell.purchase_amount_commission

        self.total_amount = total
        self.total_amount_shop = total_shop
        self.total_amount_commission = total_commission

        # повторный save без вызова цикличного .save() на sell_product
        Order.objects.filter(pk=self.pk).update(
        total_amount=self.total_amount,
        total_amount_shop=self.total_amount_shop,
        total_amount_commission=self.total_amount_commission,
    )

    def __str__(self):
        return f"Cart {self.total_amount}"


class Invoice(models.Model):
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='invoice')
    order = models.ManyToManyField(Order, blank=True, related_name='invoices')
    total_amount_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    period_start = models.DateField()
    period_end = models.DateField()
    pay_status = models.BooleanField(default=False)
    pdf = models.FileField(upload_to='vendor_invoices/', blank=True, null=True)

    def __str__(self):
        return f"Invoice {self.vendor} ({self.period_start} — {self.period_end})"

####################
class RouteSheet(models.Model):
    YES_NO_CHOICES = (
        (True, 'Yes'),
        (False, 'No'),
    )
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='route_sheet')
    employee = models.ForeignKey('vendor_employee.Employee', on_delete=models.CASCADE, related_name='route_sheet', null=True)
    courier_car = models.ForeignKey('vendor_employee.CourierCar', on_delete=models.CASCADE, related_name='route_sheet')
    order = models.ManyToManyField(Order, blank=True)
    redy = models.BooleanField(default=False, choices=YES_NO_CHOICES)
    delivery_date = models.DateField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Route Sheet for Vendor: {self.vendor.name} - {self.delivery_date}"
####################

class DocDownload(models.Model):
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, related_name='doc_downloads')
    doc = models.TextField(null=True)

    def __str__(self):
        return f"Doc for Vendor: {self.vendor.name}"

class Doc(models.Model):
    STATUS_CHOICES = (
        (True, 'Yes'),
        (False, 'No'),
    )
    sigex_id = models.CharField(max_length=255, null=True)
    vendor = models.ForeignKey('vendor.Vendor', on_delete=models.CASCADE, null=True, related_name='docs')
    buyer = models.ForeignKey('buyer.Buyer', on_delete=models.CASCADE, null=True, related_name='docs')
    document = models.ForeignKey(DocDownload, on_delete=models.CASCADE, null=True, related_name='docs')
    vendor_signed = models.BooleanField(default=False, choices=STATUS_CHOICES)
    buyer_signed = models.BooleanField(default=False, choices=STATUS_CHOICES)
    vendor_cms = models.TextField(null=True)
    buyer_cms = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    def __str__(self):
        return f"Doc for Vendor: {self.vendor.name}"


