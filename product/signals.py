from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import GiftCondition

@receiver(post_save, sender=GiftCondition)
def set_is_gift_product_on_create(sender, instance, **kwargs):
    if not instance.group:
        return

    gift_product = instance.group.gift_product
    city = instance.group.city

    from product.models import ProductRegionSettings
    settings = ProductRegionSettings.objects.filter(product=gift_product, city=city)
    for s in settings:
        s.is_gift_product = True
        s.save(update_fields=["is_gift_product"])

@receiver(post_delete, sender=GiftCondition)
def unset_is_gift_product_on_delete(sender, instance, **kwargs):
    group = instance.group
    if not group:
        return

    gift_product = group.gift_product
    city = group.city

    has_other_active = GiftCondition.objects.filter(
        group__gift_product=gift_product,
        group__city=city,
        group__isnull=False,
        active=True
    ).exclude(pk=instance.pk).exists()

    from product.models import ProductRegionSettings
    region_settings = ProductRegionSettings.objects.filter(product=gift_product, city=city)

    for setting in region_settings:
        setting.is_gift_product = has_other_active
        setting.save(update_fields=["is_gift_product"])