from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.generics import ListAPIView, UpdateAPIView
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.exceptions import NotFound
from rest_framework.views import APIView
from rest_framework.filters import OrderingFilter
from collections import defaultdict
from datetime import date
from .models import *
from django_filters.rest_framework import DjangoFilterBackend
from .serializers import *
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.permissions import AllowAny
from rest_framework.pagination import PageNumberPagination
from datetime import timedelta, date
from django.utils.dateparse import parse_date
from django.db.models import Sum, Q
from django.db import transaction
import logging
from .signals import *
from .filters import OrderFilter
from django.db.models.functions import ExtractMonth, ExtractYear



class CreateSellCartView(generics.CreateAPIView):
    """
    Создаёт товар в корзине (SellProduct с sign=True)
    """
    queryset = SellProduct.objects.all()
    serializer_class = PostSellProductSerializer
    permission_classes = [AllowAny]

logger = logging.getLogger(__name__)

class SellProductCreateView(generics.CreateAPIView):
    queryset = SellProduct.objects.all()
    serializer_class = PostSellProductSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        logger.warning("📦 Запрос на добавление товара в корзину: %s", request.data)
        response = super().create(request, *args, **kwargs)
        logger.warning("✅ Ответ после добавления: %s", response.data)
        return response

    def perform_create(self, serializer):
        skip_gift_check = self.request.data.get('skip_gift_check', False)
        region_settings_id = self.request.data.get('region_settings')
        city_id = self.request.data.get('city_id')

        product_id = self.request.data.get('product_original')
        product = OPTProduct.objects.filter(id=product_id).first()
        if not product:
            raise ValidationError("Продукт не найден.")

        if region_settings_id:
            setting = ProductRegionSettings.objects.filter(id=region_settings_id).first()
        else:
            setting = product.region_settings.filter(city_id=city_id).first()

        if not setting:
            raise ValidationError("Не найдены региональные настройки для продукта.")

        serializer.validated_data['region_settings'] = setting

        # 🏷 Установка цены (до сохранения)
        if setting.is_gift_product and not skip_gift_check:
            serializer.validated_data['price'] = 0
            serializer.validated_data['commission'] = 0
            serializer.validated_data['price_shop'] = 0
        else:
            serializer.validated_data['price'] = setting.price
            serializer.validated_data['commission'] = setting.commission
            serializer.validated_data['price_shop'] = setting.price_shop

        # ✅ Сохраняем основной продукт
        sell_product = serializer.save()

        # Если явно skip — ставим флаг вручную и выходим
        if skip_gift_check:
            sell_product.is_manual_gift = True
            sell_product._skip_signal = True
            sell_product.save(update_fields=['is_manual_gift'])
            logger.warning("⛔️ Пропущена проверка подарков (skip_gift_check=True)")
            return

        # 🎯 Автоматическое добавление обязательных продуктов (если это подарок)
        if setting.is_gift_product:
            group = product.gift_condition_groups.filter(city_id=setting.city_id, active=True).first()
            if not group:
                raise ValidationError("Для подарка нет активной группы условий в указанном городе.")

            for cond in group.conditions.all():
                exists_quantity = SellProduct.objects.filter(
                    buyer=sell_product.buyer,
                    product_original=cond.required_product,
                    region_settings__city_id=setting.city_id,
                    sign=True
                ).aggregate(total=Sum('quantity'))['total'] or 0

                if exists_quantity < cond.required_quantity:
                    diff = cond.required_quantity - exists_quantity

                    cond_setting = ProductRegionSettings.objects.filter(
                        product=cond.required_product,
                        city_id=setting.city_id
                    ).first()

                    if not cond_setting:
                        raise ValidationError(f"Нет настроек для продукта: {cond.required_product.name}")

                    sp = SellProduct.objects.create(
                        vendor=cond.required_product.vendor,
                        buyer=sell_product.buyer,
                        product_original=cond.required_product,
                        region_settings=cond_setting,
                        quantity=diff,
                        sign=True,
                        price=cond_setting.price,
                        commission=cond_setting.commission,
                        price_shop=cond_setting.price_shop,
                    )
                    sp._skip_signal = True  # ⚠️ Без сигнала
                    sp.save()
                    logger.warning("🎯 Автодобавлен обязательный товар: %s (%s шт)", cond.required_product.name, diff)

        # 🎁 Синхронизация подарков (если это обычный товар)
        def after_commit():
            try:
                from sell.signals import sync_gift_products_for_buyer
                sync_gift_products_for_buyer(sell_product.buyer, sell_product.vendor)
                logger.warning("🔁 Синхронизация подарков (после commit) для buyer %s", sell_product.buyer.id)
            except Exception as e:
                logger.error("❌ Ошибка синхронизации после commit: %s", str(e))

        transaction.on_commit(after_commit)

class UpdateSellProductStatusView(generics.UpdateAPIView):
    queryset = SellProduct.objects.all()
    serializer_class = PutStatusSellProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'


# POST запрос для создания Order
class OrderCreateView(generics.CreateAPIView):
    queryset = Order.objects.all()
    serializer_class = PostOrderSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        sell_product_ids = request.data.get('sell_product', [])
        sell_products = SellProduct.objects.select_related('region_settings', 'product_original').filter(id__in=sell_product_ids)

        errors = []
        for sp in sell_products:
            setting = sp.region_settings
            if not setting:
                errors.append(f"{sp.product_original.name}: не найдена настройка региона")
                continue

            if setting.quantity < sp.quantity:
                errors.append(f"{sp.product_original.name}: осталось {setting.quantity}, требуется {sp.quantity}")

        if len(sell_products) != len(sell_product_ids):
            found_ids = {sp.id for sp in sell_products}
            for sp_id in sell_product_ids:
                if sp_id not in found_ids:
                    errors.append(f"SellProduct ID {sp_id} не найден")

        if errors:
            raise ValidationError({"Ошибки проверки остатков": errors})

        with transaction.atomic():
            order = serializer.save()
            for sp in order.sell_product.all():
                setting = sp.region_settings
                setting.quantity -= sp.quantity
                setting.save(update_fields=["quantity"])

        headers = self.get_success_headers(serializer.data)
        return Response({
            "detail": "Заказ успешно создан",
            "order_id": order.id,
        }, status=status.HTTP_201_CREATED, headers=headers)
    

# Put/Patch запрос для обновления статуса оплаты
class PaymentOrderUpdateView(generics.UpdateAPIView):
    serializer_class = PaymentStatusOrderSerializer
    permission_classes = [AllowAny]
    queryset = Order.objects.all()
    lookup_field = 'id'  # Используем id для поиска объекта

# Put/Patch запрос для обновления статуса заказа
class OrderStatusUpdateView(generics.UpdateAPIView):
    serializer_class = OrderStatusSerializer
    permission_classes = [AllowAny]
    queryset = Order.objects.all()
    lookup_field = 'id'  # Используем id для поиска объекта

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100

# GET запрос для получения Order по buyer_id
class OrderByBuyerView(generics.ListAPIView):
    serializer_class = GetOrderSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [OrderingFilter]
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('buyer_id', openapi.IN_PATH, description="ID покупателя", type=openapi.TYPE_INTEGER),
            openapi.Parameter('from', openapi.IN_QUERY, description="Дата от (YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('to', openapi.IN_QUERY, description="Дата до (YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('order_status', openapi.IN_QUERY, description="Статус заказа", type=openapi.TYPE_INTEGER),
            openapi.Parameter('limit', openapi.IN_QUERY, description="Размер страницы", type=openapi.TYPE_INTEGER),
            openapi.Parameter('ordering', openapi.IN_QUERY, description="Сортировка: created_at или -created_at", type=openapi.TYPE_STRING),
        ]
    )
    def get_queryset(self):
        buyer_id = self.kwargs.get('buyer_id')
        if not buyer_id:
            raise ValidationError("Parameter 'buyer_id' is required.")

        from_date = self.request.query_params.get("from")
        to_date = self.request.query_params.get("to")
        status = self.request.query_params.get("order_status")

        queryset = Order.objects.filter(buyer_id=buyer_id)

        if from_date and to_date:
            queryset = queryset.filter(created_at__date__range=(from_date, to_date))

        if status:
            queryset = queryset.filter(order_status=status)

        return queryset.order_by("-created_at")
    


# GET запрос для получения Order по vendor_id
#ToDo: Разделить по разным статусов заказов
class OrderByVendorView(generics.ListAPIView):
    serializer_class = GetOrderSerializer
    permission_classes = [AllowAny]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = OrderFilter

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'vendor_id', openapi.IN_PATH,
                description="ID продавца",
                type=openapi.TYPE_INTEGER,
                required=True
            ),
        ]
    )
    def get_queryset(self):
        vendor_id = self.kwargs.get('vendor_id')
        if not vendor_id:
            raise ValidationError("Parameter 'vendor_id' is required.")

        return Order.objects.filter(
            vendor_id=vendor_id,
            order_status__in=[1, 2, 3, 4, 5]
        ).order_by('-created_at')
    
#ToDo: Разделить по разным статусов заказов
    
class OrderDetailView(generics.RetrieveAPIView):
    serializer_class = GetOrderSerializer
    queryset = Order.objects.all()  # Указываем базовый QuerySet
    lookup_field = 'id'  # Используем поле id как идентификатор заказа
    permission_classes = [AllowAny]

    def get_object(self):
        try:
            return super().get_object()
        except Order.DoesNotExist:
            raise NotFound("Order with the specified ID does not exist.")
        

class OrderUpdateView(generics.UpdateAPIView):
    serializer_class = UpdateOrderSerializer
    permission_classes = [AllowAny]
    queryset = Order.objects.all()
    lookup_field = 'id'  # Используем id для поиска объекта

class SellProductQuantityUpdateView(generics.UpdateAPIView):
    queryset = SellProduct.objects.all()
    serializer_class = PutSellProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class SellProductReturnUpdateView(generics.UpdateAPIView):
    queryset = SellProduct.objects.all()
    serializer_class = ReturnSellProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class SellProductConfirmedByBuyerView(ListAPIView):
    serializer_class = GetSellProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        buyer_id = self.kwargs.get('buyer_id')
        if not buyer_id:
            raise ValidationError("Parameter 'buyer_id' is required.")

        return SellProduct.objects.filter(
            buyer_id=buyer_id,
            sign=False
        ).order_by('vendor__name')
    
class SellProductCartByBuyerView(ListAPIView):
    serializer_class = GetSellProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        buyer_id = self.kwargs.get('buyer_id')
        if not buyer_id:
            raise ValidationError("Parameter 'buyer_id' is required.")

        return SellProduct.objects.filter(
            buyer_id=buyer_id,
            sign=True
        ).order_by('vendor__name')
    
class DeleteSellProductView(generics.DestroyAPIView):
    queryset = SellProduct.objects.all()
    serializer_class = GetSellProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

    def delete(self, request, *args, **kwargs):
        instance = self.get_object()

        # ⚠️ Найдём все заказы, где он есть
        related_orders = Order.objects.filter(sell_product=instance)

        for order in related_orders:
            order.sell_product.remove(instance)
            if order.sell_product.count() == 0:
                order_id = order.id
                order.delete()
                print(f"[ORDER AUTO-DELETE] Order {order_id} удалён, т.к. остался без SellProduct")

        # Теперь можно безопасно удалить сам SellProduct
        instance.delete()
        return Response({'detail': 'Продукт удалён'}, status=status.HTTP_204_NO_CONTENT)
    

class AddSellProductToOrderView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=AddSellProductToOrderSerializer,
        operation_summary="Добавить SellProduct в заказ",
        operation_description="Передаём order_id, buyer_id, product_original и quantity, создаётся товар и добавляется к заказу."
    )
    def patch(self, request):
        serializer = AddSellProductToOrderSerializer(data=request.data)
        if serializer.is_valid():
            sell_product = serializer.save()
            return Response({
                "message": "Товар добавлен в заказ.",
                "sell_product_id": sell_product.id
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
##################
class OrderReportView(ListAPIView):
    serializer_class = GetOrderSerializer
    permission_classes = [AllowAny]
    filter_backends = [OrderingFilter]
    ordering_fields = ['created_at', 'total_amount', 'payment_type', 'payment_status']
    ordering = ['-created_at']  # По умолчанию сортировка от нового к старому

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('from', openapi.IN_QUERY, description="Дата начала (YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('to', openapi.IN_QUERY, description="Дата окончания (YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('status', openapi.IN_QUERY, description="Статус заказа", type=openapi.TYPE_INTEGER),
            openapi.Parameter('vendor_id', openapi.IN_QUERY, description="ID продавца", type=openapi.TYPE_INTEGER),
            openapi.Parameter('payment_type', openapi.IN_QUERY, description="Тип оплаты", type=openapi.TYPE_INTEGER),
            openapi.Parameter('payment_status', openapi.IN_QUERY, description="Статус оплаты", type=openapi.TYPE_INTEGER),
            openapi.Parameter('ordering', openapi.IN_QUERY, description="Сортировка: ?ordering=created_at | -created_at | total_amount | -total_amount", type=openapi.TYPE_STRING)
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        from_date = self.request.query_params.get("from")
        to_date = self.request.query_params.get("to")
        status = self.request.query_params.get("status")
        vendor_id = self.request.query_params.get("vendor_id")
        payment_type = self.request.query_params.get("payment_type")
        payment_status = self.request.query_params.get("payment_status")

        queryset = Order.objects.all()

        if vendor_id:
            queryset = queryset.filter(vendor_id=vendor_id)

        if from_date and to_date:
            queryset = queryset.filter(created_at__date__range=(from_date, to_date))

        if status:
            queryset = queryset.filter(order_status=status)

        if payment_type:
            queryset = queryset.filter(payment_type=payment_type)

        if payment_status:
            queryset = queryset.filter(payment_status=payment_status)

        return queryset.order_by("-created_at")


class WeeklyStatsView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'vendor_id', openapi.IN_QUERY,
                description="ID продавца (vendor)",
                type=openapi.TYPE_INTEGER,
                required=False
            )
        ],
        operation_summary="Недельная выручка",
        operation_description="Считает сумму total_amount_shop только по заказам со статусом 'Получено' (order_status=3) и при необходимости — по vendor_id"
    )
    def get(self, request):
        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)

        vendor_id = request.query_params.get("vendor_id")

        queryset = Order.objects.filter(
            created_at__date__range=(start_of_week, end_of_week),
            order_status=3
        )

        if vendor_id:
            queryset = queryset.filter(vendor_id=vendor_id)

        total = queryset.aggregate(total=Sum("total_amount_shop"))['total'] or 0

        return Response({
            "week": f"{start_of_week} - {end_of_week}",
            "vendor_id": vendor_id,
            "total_amount_shop": total
        })


class CompareStatsView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('period1', openapi.IN_QUERY, description="Период 1 (формат YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('period2', openapi.IN_QUERY, description="Период 2 (формат YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('vendor_id', openapi.IN_QUERY, description="ID продавца", type=openapi.TYPE_INTEGER),
        ]
    )
    def get(self, request):
        period1 = request.query_params.get("period1")
        period2 = request.query_params.get("period2")
        vendor_id = request.query_params.get("vendor_id")

        if not period1 or not period2:
            return Response({"detail": "Оба периода обязательны"}, status=400)

        try:
            from1, to1 = map(parse_date, period1.split(","))
            from2, to2 = map(parse_date, period2.split(","))
        except Exception:
            return Response({"detail": "Неверный формат дат"}, status=400)

        q1 = Order.objects.filter(created_at__date__range=(from1, to1))
        q2 = Order.objects.filter(created_at__date__range=(from2, to2))

        if vendor_id:
            q1 = q1.filter(vendor_id=vendor_id)
            q2 = q2.filter(vendor_id=vendor_id)

        sum1 = q1.aggregate(sum=Sum("total_amount"))['sum'] or 0
        sum2 = q2.aggregate(sum=Sum("total_amount"))['sum'] or 0

        return Response({
            "period_1": {"from": from1, "to": to1, "total": sum1},
            "period_2": {"from": from2, "to": to2, "total": sum2},
        })


class ReturnOrdersView(ListAPIView):
    serializer_class = GetOrderSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('from', openapi.IN_QUERY, description="Дата начала периода(формат YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('to', openapi.IN_QUERY, description="Дата конца периода(формат YYYY-MM-DD)", type=openapi.TYPE_STRING),
            openapi.Parameter('vendor_id', openapi.IN_QUERY, description="ID продавца", type=openapi.TYPE_INTEGER),
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        from_date = self.request.query_params.get("from")
        to_date = self.request.query_params.get("to")
        vendor_id = self.request.query_params.get("vendor_id")

        queryset = Order.objects.filter(
            Q(order_status=5) |
            Q(sell_product__return_quantity__gt=0),
            created_at__date__range=(from_date, to_date)
        )

        if vendor_id:
            queryset = queryset.filter(vendor_id=vendor_id)

        return queryset.distinct().order_by("-created_at")

##################
# 1) POST — создание маршрута
class RouteSheetCreateView(generics.CreateAPIView):
    queryset = RouteSheet.objects.all()
    serializer_class = PostRouteSheetSerializer
    permission_classes = [AllowAny]

# 2) PUT/PATCH — назначить сотрудника
class RouteSheetAssignEmployeeView(generics.UpdateAPIView):
    queryset = RouteSheet.objects.all()
    serializer_class = PutEmployeeRouteSheetSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'

# 3) PUT/PATCH — добавить/обновить заказы
class RouteSheetAssignOrdersView(generics.UpdateAPIView):
    queryset = RouteSheet.objects.all()
    serializer_class = PutOrderRouteSheetSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'

# 4) GET — получить по ID
class RouteSheetDetailView(generics.RetrieveAPIView):
    queryset = RouteSheet.objects.all()
    serializer_class = GetRouteSheetSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'

# 5) GET — список по vendor
class RouteSheetByVendorView(generics.ListAPIView):
    serializer_class = GetRouteSheetSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        vendor_id = self.kwargs.get("vendor_id")
        return RouteSheet.objects.filter(vendor_id=vendor_id).order_by("-created_at")

# 6) GET — список по employee
class RouteSheetByEmployeeView(generics.ListAPIView):
    serializer_class = GetRouteSheetSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        employee_id = self.kwargs.get("employee_id")
        return RouteSheet.objects.filter(employee_id=employee_id).order_by("-created_at")
    
# 7) GET — список по warehouse    
class RouteSheetListForWarehouseView(ListAPIView):
    serializer_class = WarehouseRouteSheetSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'delivery_date',
                openapi.IN_QUERY,
                description="Фильтрация по дате доставки (формат YYYY-MM-DD)",
                type=openapi.TYPE_STRING,
                required=False
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        vendor_id = self.kwargs.get("vendor_id")
        if not vendor_id:
            raise ValidationError("vendor_id обязателен")

        delivery_date = self.request.query_params.get("delivery_date")

        queryset = RouteSheet.objects.filter(
            vendor_id=vendor_id,
            order__isnull=False
        ).distinct()

        if delivery_date:
            queryset = queryset.filter(delivery_date=delivery_date)

        return queryset.order_by("-created_at")
    
class RouteSheetProductSummaryView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, courier_car_id):
        try:
            route = RouteSheet.objects.get(courier_car_id=courier_car_id, order__isnull=False)
        except RouteSheet.DoesNotExist:
            raise NotFound("Маршрут не найден или не содержит заказов")

        product_summary = defaultdict(int)

        for order in route.order.all():
            for sell_product in order.sell_product.all():
                product = sell_product.product_original
                product_summary[(product.id, product.name)] += sell_product.quantity

        products = [
            {"product_id": pid, "product_name": name, "total_quantity": qty}
            for (pid, name), qty in product_summary.items()
        ]

        data = {
            "courier_car": {
                "id": route.courier_car.id,
                "model": route.courier_car.car_model,
                "number": route.courier_car.car_number
            },
            "delivery_date": route.delivery_date,
            "products": products
        }

        serializer = WarehouseRouteSheetSummarySerializer(data)
        return Response(serializer.data)
    
class RouteSheetRedyUpdateView(UpdateAPIView):
    queryset = RouteSheet.objects.all()
    serializer_class = PutRedyWarehouseRouteSheetSerializer
    permission_classes = [AllowAny]
    lookup_field = 'pk'

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        old_redy = instance.redy

        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # Если redy поменялся с False на True — обновляем все заказы
        if not old_redy and serializer.validated_data.get("redy") is True:
            related_orders = instance.order.all()
            for order in related_orders:
                order.order_status = 2  # Доставка
                order.save(update_fields=["order_status"])

        return Response({
            "detail": "Маршрут обновлён",
            "redy": serializer.data["redy"]
        })
    

class InvoiceListAPIView(APIView):
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('vendor_id', openapi.IN_QUERY, description="ID поставщика (Vendor)", type=openapi.TYPE_INTEGER),
            openapi.Parameter('month', openapi.IN_QUERY, description="Месяц (1–12)", type=openapi.TYPE_INTEGER),
            openapi.Parameter('year', openapi.IN_QUERY, description="Год (например, 2025)", type=openapi.TYPE_INTEGER),
            openapi.Parameter('pay_status', openapi.IN_QUERY, description="Статус оплаты: true / false", type=openapi.TYPE_BOOLEAN),
        ]
    )
    def get(self, request):
        vendor_id = request.query_params.get('vendor_id')
        month = request.query_params.get('month')
        year = request.query_params.get('year')
        pay_status = request.query_params.get('pay_status')

        queryset = Invoice.objects.all().order_by('-created_at')

        if vendor_id:
            queryset = queryset.filter(vendor_id=vendor_id)

        if month:
            queryset = queryset.annotate(m=ExtractMonth('period_start')).filter(m=month)

        if year:
            queryset = queryset.annotate(y=ExtractYear('period_start')).filter(y=year)

        if pay_status is not None:
            if pay_status.lower() == 'true':
                queryset = queryset.filter(pay_status=True)
            elif pay_status.lower() == 'false':
                queryset = queryset.filter(pay_status=False)

        serializer = InvoiceSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
###################

class DocDownloadCreateView(generics.CreateAPIView):
    queryset = DocDownload.objects.all()
    serializer_class = DocDownloadSerializer
    permission_classes = [AllowAny]

class DocDownloadByVendorView(generics.ListAPIView):
    serializer_class = DocDownloadSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        vendor_id = self.kwargs.get('vendor_id')  # Получаем vendor_id из URL
        return DocDownload.objects.filter(vendor_id=vendor_id)

class DocCreateView(generics.CreateAPIView):
    queryset = Doc.objects.all()
    serializer_class = DocSerializer
    permission_classes = [AllowAny] # Разрешаем доступ всем


class VendorDocCreateView(generics.CreateAPIView):
    queryset = Doc.objects.all()
    serializer_class = VendorDocSerializer
    permission_classes = [AllowAny]

class VendorDocDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = VendorDocSerializer
    permission_classes = [AllowAny]
    queryset = Doc.objects.all()
    lookup_field = 'id'  # Используем id для поиска объекта

class BuyerDocUpdateView(generics.UpdateAPIView):
    queryset = Doc.objects.all()
    serializer_class = BuyerDocSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'  # Используем doc_id для поиска

class UpdateSigexView(generics.UpdateAPIView):
    queryset = Doc.objects.all()
    serializer_class = SigexSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'  # Поиск объекта по его ID

class VendorDocsListView(ListAPIView):
    serializer_class = DocSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        vendor_id = self.kwargs.get('vendor_id')  # Получаем vendor_id из URL
        return Doc.objects.filter(vendor_id=vendor_id)
    
class BuyerDocsListView(ListAPIView):
    serializer_class = DocSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        buyer_id = self.kwargs.get('buyer_id')  # Получаем buyer_id из URL
        return Doc.objects.filter(buyer_id=buyer_id)
    
class DocDetailView(generics.RetrieveAPIView):
    queryset = Doc.objects.all()
    serializer_class = DocSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'  # Поиск осуществляется по doc_id