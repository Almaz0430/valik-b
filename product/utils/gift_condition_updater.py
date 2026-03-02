from datetime import date
from django.db.models import Q
from product.models import GiftCondition, OPTProduct

def update_gift_conditions():
    today = date.today()

    # Обновляем статусы активных условий по дате
    GiftCondition.objects.update(
        active=False  # Сброс перед фильтрацией
    )
    GiftCondition.objects.filter(
        Q(start_date__lte=today) | Q(start_date__isnull=True),
        Q(finish_date__gte=today) | Q(finish_date__isnull=True)
    ).update(active=True)

    # Обновляем статус is_gift_product у OPTProduct
    all_products = OPTProduct.objects.all()
    for product in all_products:
        has_active_conditions = product.gift_conditions.filter(active=True).exists()
        if product.is_gift_product != has_active_conditions:
            product.is_gift_product = has_active_conditions
            product.save(update_fields=["is_gift_product"])