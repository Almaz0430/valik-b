from celery import shared_task
from datetime import date
from .models import GiftConditionGroup, ProductRegionSettings, GiftConditionLog
import logging


logger = logging.getLogger(__name__)

@shared_task
def sync_gift_conditions_task():
    today = date.today()
    groups = GiftConditionGroup.objects.select_related('gift_product', 'city')

    for group in groups:
        old_active = group.active
        new_active = True

        if group.start_date and today < group.start_date:
            new_active = False
        if group.finish_date and today > group.finish_date:
            new_active = False

        if old_active != new_active:
            logger.info(f"[GiftCondition] {group} changed: {old_active} → {new_active}")
            GiftConditionLog.objects.create(group=group, was_active=old_active, now_active=new_active)

        group.active = new_active
        group.save(update_fields=['active'])

        ProductRegionSettings.objects.filter(product=group.gift_product, city=group.city).update(
            is_gift_product=new_active
        )