import logging
from django.db.models.signals import m2m_changed, post_save, post_delete
from django.dispatch import receiver
from django.db import transaction
from .models import Order, SellProduct
from product.models import *

logger = logging.getLogger(__name__)

# Пересчёт итогов заказа
def recalculate_order_totals(order):
    try:
        total = 0
        total_shop = 0
        total_commission = 0

        for sell in order.sell_product.all():
            total += sell.purchase_amount_price
            total_shop += sell.purchase_amount_price_shop
            total_commission += sell.purchase_amount_commission

        order.total_amount = total
        order.total_amount_shop = total_shop
        order.total_amount_commission = total_commission

        order.save(update_fields=[
            "total_amount",
            "total_amount_shop",
            "total_amount_commission",
            "order_status"
        ])

        logger.info(f"[ORDER SIGNAL] Перерасчёт завершён ✅ → Order ID {order.id}")

    except Exception as e:
        logger.error(f"[ORDER SIGNAL] Ошибка перерасчёта Order ID {order.id} ❌ → {e}")


# Синхронизация подарков
def sync_gift_products_for_buyer(buyer, vendor):
    cart_items = list(
        SellProduct.objects.filter(buyer=buyer, vendor=vendor, sign=True)
        .select_related('product_original', 'region_settings')
    )
    cart_product_ids = {item.product_original_id for item in cart_items}

    gift_groups = GiftConditionGroup.objects.filter(
        vendor=vendor,
        active=True
    ).distinct()

    for group in gift_groups:
        gift = group.gift_product
        city_id = group.city_id
        conditions = group.conditions.all()

        if not conditions.exists():
            continue

        possible_gift_count = None

        for condition in conditions:
            try:
                item = next(i for i in cart_items if i.product_original_id == condition.required_product_id and i.region_settings.city_id == city_id)
                count = item.quantity // condition.required_quantity
                possible_gift_count = count if possible_gift_count is None else min(possible_gift_count, count)
            except StopIteration:
                possible_gift_count = 0
                break

        gift_in_cart = next(
            (i for i in cart_items if i.product_original_id == gift.id and i.region_settings.city_id == city_id),
            None
        )

        if possible_gift_count and possible_gift_count > 0:
            if gift_in_cart:
                if gift_in_cart.quantity != possible_gift_count:
                    gift_in_cart._skip_signal = True  # ⚠️ Добавлено
                    gift_in_cart.quantity = possible_gift_count
                    gift_in_cart.save()
            else:
                setting = ProductRegionSettings.objects.filter(product=gift, city_id=city_id).first()
                if not setting:
                    continue

                sp = SellProduct.objects.create(
                    vendor=vendor,
                    buyer=buyer,
                    product_original=gift,
                    region_settings=setting,
                    quantity=possible_gift_count,
                    price=0,
                    price_shop=0,
                    commission=0,
                    sign=True,
                )
                sp._skip_signal = True  # ⚠️ Добавлено
                sp.save()
        elif gift_in_cart and not getattr(gift_in_cart, "is_manual_gift", False):
            gift_in_cart._skip_signal = True  # ⚠️ Добавлено
            gift_in_cart.delete()


@receiver(post_save, sender=SellProduct)
def sync_gifts_on_save(sender, instance, **kwargs):
    if getattr(instance, '_skip_signal', False):
        logger.warning("⚠️ sync_gifts_on_save отключён флагом _skip_signal")
        return

    if not instance.sign or instance.is_manual_gift:
        return
    if instance.product_original.region_settings.filter(is_gift_product=True).exists():
        return
    if instance.quantity == 0:
        return

    # 🧠 Проверка: менялось ли количество?
    if hasattr(instance, '_old_quantity') and instance.quantity == instance._old_quantity:
        logger.info("ℹ️ Количество не изменилось — сигнал не вызван повторно для %s", instance.product_original.name)
        return

    def after_commit():
        sync_gift_products_for_buyer(instance.buyer, instance.vendor)
        logger.warning("🔁 ПЕРЕСЧЁТ ПОДАРКОВ (save/PUT) → %s", instance.product_original.name)

    transaction.on_commit(after_commit)


@receiver(post_delete, sender=SellProduct)
def sync_gifts_on_delete(sender, instance, **kwargs):
    if not instance.sign:
        return
    if instance.is_manual_gift:
        return

    def after_commit():
        from sell.signals import sync_gift_products_for_buyer
        sync_gift_products_for_buyer(instance.buyer, instance.vendor)
        logger.warning("🔁 ПЕРЕСЧЁТ ПОДАРКОВ (delete) → %s", instance.product_original.name)

    transaction.on_commit(after_commit)


@receiver(m2m_changed, sender=Order.sell_product.through)
def order_sellproduct_m2m_handler(sender, instance, action, pk_set, **kwargs):
    if action in ['post_add', 'post_remove', 'post_clear']:
        logger.info(f"[ORDER SIGNAL] M2M {action} → Обновляем заказ ID {instance.id}")
        recalculate_order_totals(instance)


@receiver(post_save, sender=SellProduct)
def sellproduct_saved_handler(sender, instance, created, **kwargs):
    orders = Order.objects.filter(sell_product=instance)
    for order in orders:
        recalculate_order_totals(order)


@receiver(post_save, sender=Order)
def update_sellproduct_sign_on_order_status_change(sender, instance, created, **kwargs):
    if instance.order_status == 1:
        updated = instance.sell_product.update(sign=False)
        print(f"[SIGN UPDATE] Установлен sign=False для {updated} SellProduct в заказе {instance.id}")


@receiver(m2m_changed, sender=Order.sell_product.through)
def decrease_product_quantity_on_order_add_remove(sender, instance, action, pk_set, **kwargs):
    if instance.order_status != 1:
        return

    if action in ['post_add', 'post_remove']:
        for pk in pk_set:
            try:
                sell_product = SellProduct.objects.select_related('region_settings').get(pk=pk)
                setting = sell_product.region_settings
                if not setting:
                    continue

                if action == 'post_add':
                    setting.quantity = max(setting.quantity - sell_product.sell_quantity, 0)
                    print(f"[STOCK DECREASE] {setting.product.name} → -{sell_product.sell_quantity}")
                elif action == 'post_remove':
                    setting.quantity += sell_product.sell_quantity
                    print(f"[STOCK RESTORE] {setting.product.name} → +{sell_product.sell_quantity}")
                setting.save(update_fields=['quantity'])

            except SellProduct.DoesNotExist:
                continue


@receiver(post_save, sender=Order)
def adjust_quantity_on_order_status_change(sender, instance, created, **kwargs):
    if not created and instance.order_status == 1:
        for sell_product in instance.sell_product.all():
            setting = sell_product.region_settings
            if setting:
                setting.quantity = max(setting.quantity - sell_product.sell_quantity, 0)
                setting.save(update_fields=['quantity'])
                print(f"[STOCK SYNC] {setting.product.name} → -{sell_product.sell_quantity}")