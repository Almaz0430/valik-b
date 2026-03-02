from django.core.management.base import BaseCommand
from django.utils import timezone
from product.models import GiftCondition, OPTProduct
from django.db.models import Q


class Command(BaseCommand):
    help = 'Обновляет статус active у GiftCondition и is_gift_product у OPTProduct'

    def handle(self, *args, **kwargs):
        today = timezone.now().date()

        updated_conditions = 0
        disabled_conditions = 0

        # Отключаем все, у кого дата вышла
        to_disable = GiftCondition.objects.exclude(
            Q(start_date__lte=today) | Q(start_date__isnull=True),
            Q(finish_date__gte=today) | Q(finish_date__isnull=True)
        ).filter(active=True)
        disabled_conditions = to_disable.update(active=False)

        # Включаем все, у кого дата подходит
        to_enable = GiftCondition.objects.filter(
            Q(start_date__lte=today) | Q(start_date__isnull=True),
            Q(finish_date__gte=today) | Q(finish_date__isnull=True),
            active=False
        )
        updated_conditions = to_enable.update(active=True)

        # Обновляем is_gift_product
        for product in OPTProduct.objects.all():
            has_active_gift = product.gift_conditions.filter(active=True).exists()
            if product.is_gift_product != has_active_gift:
                product.is_gift_product = has_active_gift
                product.save(update_fields=["is_gift_product"])

        self.stdout.write(self.style.SUCCESS(f'Обновлено {updated_conditions} условий, отключено {disabled_conditions}'))