import os
from datetime import date
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.db.models import Sum
from django.utils.timezone import now
from django.db import transaction
from celery import shared_task

from weasyprint import HTML
from .models import Invoice, Order
from vendor.models import Vendor

@shared_task
def safe_generate_invoice():
    today = now().date()

    # Определяем границы периода
    if today.day >= 25:
        period_start = date(today.year, today.month, 25)
        period_end = date(today.year + (today.month == 12), (today.month % 12) + 1, 24)
    else:
        prev_month = today.month - 1 or 12
        year = today.year - (1 if today.month == 1 else 0)
        period_start = date(year, prev_month, 25)
        period_end = date(today.year, today.month, 24)

    for vendor in Vendor.objects.all():
        # Пропускаем, если уже есть инвойс
        if Invoice.objects.filter(vendor=vendor, period_start=period_start, period_end=period_end).exists():
            continue

        orders = Order.objects.filter(
            vendor=vendor,
            delevery_date__gte=period_start,
            delevery_date__lte=period_end,
            order_status__in=[1, 2, 3]
        )

        if not orders.exists():
            continue

        # Пересчитываем суммы в Order из SellProduct
        for order in orders:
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
            order.save()

        total_commission_all = orders.aggregate(total=Sum('total_amount_commission'))['total'] or 0

        if total_commission_all > 0:
            with transaction.atomic():
                invoice = Invoice.objects.create(
                    vendor=vendor,
                    total_amount_commission=total_commission_all,
                    period_start=period_start,
                    period_end=period_end
                )
                invoice.order.set(orders)

                # Рендер PDF
                html = render_to_string('invoices/vendor_invoice_template.html', {
                    'invoice': invoice,
                    'orders': orders,
                    'vendor': vendor,
                })

                pdf_path = os.path.join(settings.MEDIA_ROOT, f'vendor_invoices/invoice_{invoice.id}.pdf')
                os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
                HTML(string=html).write_pdf(pdf_path)

                invoice.pdf.name = f'vendor_invoices/invoice_{invoice.id}.pdf'
                invoice.save()

                # Email отправка
                email = EmailMessage(
                    subject='Счёт по комиссии за период',
                    body=f"Добрый день! Во вложении счёт за период с {period_start} по {period_end}.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[vendor.email],
                )
                email.attach_file(pdf_path)
                email.send(fail_silently=False)