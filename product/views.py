from django.shortcuts import render, get_object_or_404
from rest_framework.generics import GenericAPIView
from rest_framework import generics, viewsets
from drf_yasg.utils import swagger_auto_schema
from rest_framework.pagination import PageNumberPagination
from drf_yasg import openapi
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.views import APIView
from rest_framework.exceptions import NotFound
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny
from rest_framework.generics import RetrieveAPIView, ListAPIView, CreateAPIView, UpdateAPIView, DestroyAPIView
from rest_framework.permissions import IsAuthenticated
from .tasks import sync_gift_conditions_task
from rest_framework import status
from .serializers import *
from .models import *
from .serializer import *
from .filters import *


# Create your views here.
class CountryDetailView(ListAPIView):
    queryset = Country.objects.all()
    serializer_class = CountrySerializer
    permission_classes = [AllowAny]


class CityDetailView(ListAPIView):
    queryset = City.objects.all()
    serializer_class = CitySerializer
    permission_classes = [AllowAny]


class CategoryDetailView(ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class SubCategoryDetailView(ListAPIView):
    queryset = SubCategory.objects.all()
    serializer_class = SubCategorySerializer
    permission_classes = [AllowAny]


class OPTProductCreateView(CreateAPIView):
    queryset = OPTProduct.objects.all()
    serializer_class = OPTProductSerializer
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        print("Пришел запрос на создание OPTProduct:")
        print(dict(request.data))  # приведение к словарю для читаемости
        return super().create(request, *args, **kwargs)


class OPTProductUpdateView(generics.UpdateAPIView):
    queryset = OPTProduct.objects.all()
    serializer_class = OPTProductSerializer
    permission_classes = [AllowAny]

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100


class VendorProductsListView(generics.ListAPIView):
    pagination_class = StandardResultsSetPagination
    serializer_class = OPTProductSerSerializer
    permission_classes = [AllowAny]


    def get_queryset(self):
        vendor_id = self.kwargs.get('vendor_id')
        return OPTProduct.objects.filter(vendor_id=vendor_id).order_by('-created_at')

class CustomPagination(PageNumberPagination):
    page_size = 20  # Количество записей на странице
    page_size_query_param = 'page_size'
    max_page_size = 100

class SubCategorySerDetailView(GenericAPIView):
    queryset = SubCategory.objects.all()
    serializer_class = OPTProductSerSerializer
    permission_classes = [AllowAny]
    pagination_class = CustomPagination

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'city_id',
                openapi.IN_QUERY,
                description="ID города для фильтрации ProductRegionSettings",
                type=openapi.TYPE_INTEGER,
                required=False
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        sub_category_id = self.kwargs.get('pk')
        city_id = request.query_params.get("city_id")

        products = OPTProduct.objects.filter(
            sub_category_id=sub_category_id,
            active=True
        )

        paginator = self.pagination_class()
        paginated_products = paginator.paginate_queryset(products, request)
        serializer = self.get_serializer(
            paginated_products,
            many=True,
            context={'city_id': city_id}
        )

        return paginator.get_paginated_response(serializer.data)


class VendorSubCategoryProductListView(GenericAPIView):
    serializer_class = OPTProductSerSerializer
    permission_classes = [AllowAny]
    pagination_class = CustomPagination

    def get(self, request, vendor_id, sub_category_id, *args, **kwargs):
        products = OPTProduct.objects.filter(
            vendor_id=vendor_id,
            sub_category_id=sub_category_id
        ).order_by('-created_at')

        paginator = self.pagination_class()
        paginated_products = paginator.paginate_queryset(products, request)
        serializer = self.get_serializer(paginated_products, many=True)

        return paginator.get_paginated_response(serializer.data)

class AllProductSearchView(generics.ListAPIView):
    queryset = OPTProduct.objects.all().order_by('-created_at')
    serializer_class = OPTProductSerSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = GlobalProductSearchFilter
    permission_classes = [AllowAny]

class VendorProductSearchView(generics.ListAPIView):
    serializer_class = OPTProductSerSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = VendorProductSearchFilter
    permission_classes = [AllowAny]

    def get_queryset(self):
        vendor_id = self.kwargs['vendor_id']
        queryset = OPTProduct.objects.filter(vendor_id=vendor_id).order_by('-created_at')

        city_id = self.request.query_params.get('city_id')
        if city_id:
            queryset = queryset.filter(region_settings__city_id=city_id)

        return queryset

class OPTProductGetView(ListAPIView):
    queryset = OPTProduct.objects.all()
    serializer_class = OPTProductGetSerializer
    permission_classes = [AllowAny]

class OPTProductDetailView(RetrieveAPIView):
    queryset = OPTProduct.objects.all()
    serializer_class = GetOPTProductSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'city_id',
                in_=openapi.IN_QUERY,
                description='ID города для фильтрации региональных настроек',
                type=openapi.TYPE_INTEGER,
                required=False
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['city_id'] = self.request.query_params.get('city_id')
        context['request'] = self.request
        return context
        
class UpdateOPTProductImageView(generics.UpdateAPIView):
    queryset = OPTProduct.objects.all()
    serializer_class = OPTProductPhotoSerializer
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]
    lookup_field = 'id'  # Поиск объекта по его ID

class UpdateActiveOPTProductView(generics.UpdateAPIView):
    queryset = OPTProduct.objects.all()
    serializer_class = ActiveOPTProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'


class OPTProductPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100

class OPTProductAdvancedSearchView(ListAPIView):
    serializer_class = OPTProductSerSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = OPTProductFilter
    ordering_fields = ['price', 'created_at']
    ordering = ['-created_at']
    pagination_class = OPTProductPagination

    def get_queryset(self):
        queryset = OPTProduct.objects.filter(active=True)
        search = self.request.query_params.get('search')
        category = self.request.query_params.get('category')
        sub_category = self.request.query_params.get('sub_category')
        vendor_id = self.request.query_params.get('vendor_id')
        city_id = self.request.query_params.get('city_id')

        has_filters = any([search, category, sub_category, vendor_id])

        if has_filters:
            if search:
                queryset = queryset.filter(name__icontains=search)
            if category:
                queryset = queryset.filter(sub_category__category_id=category)
            if sub_category:
                queryset = queryset.filter(sub_category_id=sub_category)
            if vendor_id:
                queryset = queryset.filter(vendor_id=vendor_id)

        else:
            # Показываем товары с остатком
            base_queryset = queryset.filter(region_settings__quantity__gt=0)

            if city_id:
                gift_ids = GiftConditionGroup.objects.filter(
                    city_id=city_id,
                    active=True
                ).values_list('gift_product_id', flat=True)

                gift_queryset = queryset.filter(id__in=gift_ids)

                queryset = base_queryset | gift_queryset
            else:
                queryset = base_queryset

        return queryset.distinct()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['city_id'] = self.request.query_params.get('city_id')
        return context


class OPTProductBulkUpdateView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=BulkUpdateProductSerializer,
        operation_summary="Обновление региональных настроек продуктов по bar_code у vendor'а",
        operation_description="Изменяет quantity, measurement_type и/или price у ProductRegionSettings по bar_code и vendor_id"
    )
    def patch(self, request):
        serializer = BulkUpdateProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        vendor_id = serializer.validated_data['vendor_id']
        city_id = serializer.validated_data.get('city_id')  # добавь это в сериализатор!
        updates = serializer.validated_data['updates']

        updated = []
        not_found = []

        for update_data in updates:
            bar_code = update_data['bar_code']
            quantity = update_data.get('quantity')
            measurement_type = update_data.get('measurement_type')
            price = update_data.get('price')

            try:
                product = OPTProduct.objects.get(bar_code=bar_code, vendor_id=vendor_id)
            except OPTProduct.DoesNotExist:
                not_found.append(bar_code)
                continue

            try:
                region_setting = ProductRegionSettings.objects.get(product=product, city_id=city_id)
            except ProductRegionSettings.DoesNotExist:
                not_found.append(bar_code)
                continue

            changed_fields = []
            if quantity is not None:
                region_setting.quantity = int(quantity)
                changed_fields.append('quantity')
            if measurement_type is not None:
                region_setting.measurement_type = measurement_type
                changed_fields.append('measurement_type')
            if price is not None:
                region_setting.price = Decimal(price)
                changed_fields.append('price')

            region_setting.save()

            updated.append({
                "bar_code": bar_code,
                "updated_fields": changed_fields
            })

        return Response({
            "updated": updated,
            "not_found_bar_codes": not_found,
            "total_updated": len(updated),
            "total_failed": len(not_found)
        }, status=200)
    

class GiftConditionByCityView(generics.ListAPIView):
    serializer_class = GiftConditionByCitySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        city_id = self.kwargs.get('city_id')
        return GiftCondition.objects.filter(city_id=city_id, active=True)\
            .select_related('gift_product', 'required_product', 'city')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['city_id'] = self.kwargs.get('city_id')
        return context


class GiftConditionByVendorView(generics.ListAPIView):
    serializer_class = GiftConditionGroupWithConditionsSerializer
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                name="active",
                in_=openapi.IN_QUERY,
                description="Фильтр по активности: true / false / null (все)",
                required=False,
                type=openapi.TYPE_STRING,
                enum=["true", "false", "null"]
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        vendor_id = self.kwargs.get("vendor_id")
        queryset = GiftConditionGroup.objects.filter(vendor_id=vendor_id)

        active_param = self.request.query_params.get("active")

        if active_param is not None:
            if active_param.lower() == 'true':
                queryset = queryset.filter(active=True)
            elif active_param.lower() == 'false':
                queryset = queryset.filter(active=False)
            # null — не фильтруем

        return queryset


class GiftConditionGroupCreateView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        request_body=GiftConditionCreateSerializer,
        operation_summary="Создание группы условий подарка",
        operation_description="Создаёт новую группу условий с привязкой к городу, продавцу и подарочному продукту",
        responses={201: openapi.Response("Создано", GiftConditionCreateSerializer)}
    )
    def post(self, request):
        serializer = GiftConditionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        group = serializer.save()
        return Response({"group_id": group.id}, status=status.HTTP_201_CREATED)

class GiftConditionGroupPatchView(generics.UpdateAPIView):
    queryset = GiftConditionGroup.objects.all()
    serializer_class = GiftConditionGroupUpdateSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class GiftConditionGroupUpdateView(generics.UpdateAPIView):
    queryset = GiftConditionGroup.objects.all()
    serializer_class = GiftConditionGroupSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class GiftConditionDeleteView(generics.DestroyAPIView):
    queryset = GiftCondition.objects.all()
    serializer_class = GiftConditionSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class DeleteGiftConditionGroupView(DestroyAPIView):
    queryset = GiftConditionGroup.objects.all()
    permission_classes = [AllowAny]  # или [AllowAny], если не проверяешь
    serializer_class = GiftConditionOPTProductGroupSerializer

    def perform_destroy(self, instance):
        instance.conditions.all().delete()  # удаляем все условия
        instance.delete()

class GiftConditionListByGiftProductView(generics.ListAPIView):
    serializer_class = GiftConditionGroupWithConditionsSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        gift_product_id = self.kwargs.get('gift_product_id')
        city_id = self.request.query_params.get('city_id')

        queryset = GiftConditionGroup.objects.filter(gift_product_id=gift_product_id)

        if city_id:
            queryset = queryset.filter(city_id=city_id)

        return queryset

# class UpdateGiftMinOrderProductView(generics.UpdateAPIView):
#     queryset = OPTProduct.objects.all()
#     serializer_class = GiftMinOrderProductSerializer
#     permission_classes = [AllowAny]
#     lookup_field = 'id'


class GiftProductListView(ListAPIView):
    serializer_class = GiftProductSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    ordering_fields = ['price', 'created_at']
    ordering = ['-created_at']
    pagination_class = OPTProductPagination

    def get_queryset(self):
        city_id = self.request.query_params.get('city_id')

        queryset = OPTProduct.objects.filter(
            active=True,
            region_settings__is_gift_product=True
        ).select_related('vendor').distinct()

        if city_id:
            queryset = queryset.filter(region_settings__city_id=city_id)

        return queryset
    

class DeliveryDayBulkCreateView(generics.CreateAPIView):
    serializer_class = DeliveryDayBulkCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        delivery_days = serializer.save()

        read_serializer = DeliveryDaySerializer(delivery_days)
        return Response(read_serializer.data, status=status.HTTP_201_CREATED)


class DeliveryDayDeleteView(generics.DestroyAPIView):
    queryset = DeliveryDay.objects.all()
    serializer_class = DeliveryDaySerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

class DeliveryDaysSimpleListView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'vendor_id', openapi.IN_QUERY,
                description="ID продавца (vendor)",
                type=openapi.TYPE_INTEGER,
                required=True
            ),
            openapi.Parameter(
                'district_id', openapi.IN_QUERY,
                description="ID района (district)",
                type=openapi.TYPE_INTEGER,
                required=False
            ),
        ],
        operation_summary="Список дней доставки",
        operation_description="Возвращает список дней недели доставки по vendor_id (обязательно) и district_id (необязательно)"
    )
    def get(self, request):
        vendor_id = request.query_params.get('vendor_id')
        district_id = request.query_params.get('district_id')

        if not vendor_id:
            raise ValidationError("vendor_id обязателен")

        queryset = DeliveryDay.objects.filter(vendor_id=vendor_id)
        if district_id:
            queryset = queryset.filter(district_id=district_id)

        result = [
            {
                "district_id": day.district_id,
                "district": day.district.name,
                "day_of_week": [dow.day_of_week for dow in day.day_of_week.all()],
                "day_names": [str(dow) for dow in day.day_of_week.all()],
            }
            for day in queryset.prefetch_related("day_of_week", "district").order_by("district_id")
        ]

        return Response({
            "vendor_id": vendor_id,
            "delivery_days": result
        })
    
class DistrictListView(generics.ListAPIView):
    serializer_class = DistrictSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        city_id = self.request.query_params.get('city_id')
        if city_id:
            return District.objects.filter(city_id=city_id)
        return District.objects.all()
    
# class GiftConditionListView(ListAPIView):
#     serializer_class = GiftProdConditionSerializer
#     permission_classes = [AllowAny]

#     @swagger_auto_schema(
#         manual_parameters=[
#             openapi.Parameter(
#                 'vendor_id', openapi.IN_QUERY,
#                 description="ID продавца (vendor)",
#                 type=openapi.TYPE_INTEGER
#             ),
#             openapi.Parameter(
#                 'active', openapi.IN_QUERY,
#                 description="Фильтрация по активности (true / false)",
#                 type=openapi.TYPE_BOOLEAN
#             ),
#         ],
#         operation_summary="Получить список условий акций",
#         operation_description="Можно фильтровать по vendor_id и активности"
#     )
#     def get(self, request, *args, **kwargs):
#         return super().get(request, *args, **kwargs)

#     def get_queryset(self):
#         qs = GiftCondition.objects.all()
#         vendor_id = self.request.query_params.get("vendor_id")
#         active = self.request.query_params.get("active")

#         if vendor_id:
#             qs = qs.filter(vendor_id=vendor_id)

#         if active is not None:
#             if active.lower() == 'true':
#                 qs = qs.filter(active=True)
#             elif active.lower() == 'false':
#                 qs = qs.filter(active=False)
#             else:
#                 raise ValidationError("active должен быть 'true' или 'false'")

#         return qs
    

class ProductRegionSettingsCreateView(generics.CreateAPIView):
    queryset = ProductRegionSettings.objects.all()
    serializer_class = PostProductRegionSettingsSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        product = request.data.get('product')
        city = request.data.get('city')
        exists = ProductRegionSettings.objects.filter(product_id=product, city_id=city).exists()
        if exists:
            return Response({'detail': 'Настройка для данного города уже существует'}, status=400)
        return super().create(request, *args, **kwargs)


class ProductRegionSettingsUpdateView(generics.UpdateAPIView):
    queryset = ProductRegionSettings.objects.all()
    serializer_class = ProductRegionSettingsSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'


class ProductRegionSettingsPartialUpdateView(generics.UpdateAPIView):
    queryset = ProductRegionSettings.objects.all()
    serializer_class = ProductRegionSettingsSerializer
    permission_classes = [AllowAny]
    lookup_field = 'id'

    def patch(self, request, *args, **kwargs):
        return self.partial_update(request, *args, **kwargs)


class ProductRegionSettingsDeleteView(generics.DestroyAPIView):
    queryset = ProductRegionSettings.objects.all()
    permission_classes = [AllowAny]
    lookup_field = 'id'

########################
class CatalogProductPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class CatalogProductPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class CatalogOverviewView(GenericAPIView):
    permission_classes = [AllowAny]
    pagination_class = CatalogProductPagination
    serializer_class = MainOPTProductSerializer

    def get_queryset(self):
        return OPTProduct.objects.none()

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('city_id', openapi.IN_QUERY, description="ID города", type=openapi.TYPE_INTEGER, required=True),
            openapi.Parameter('vendor_id', openapi.IN_QUERY, description="Фильтр по продавцам (через запятую)", type=openapi.TYPE_STRING, required=False),
            openapi.Parameter('category_id', openapi.IN_QUERY, description="Фильтр по категории", type=openapi.TYPE_INTEGER, required=False),
            openapi.Parameter('subcategory_id', openapi.IN_QUERY, description="Фильтр по подкатегории", type=openapi.TYPE_INTEGER, required=False),
            openapi.Parameter('page', openapi.IN_QUERY, description="Номер страницы", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="Размер страницы", type=openapi.TYPE_INTEGER),
        ]
    )
    def get(self, request, *args, **kwargs):
        city_id = request.query_params.get('city_id')
        vendor_id_param = request.query_params.get('vendor_id')
        category_id = request.query_params.get('category_id')
        subcategory_id = request.query_params.get('subcategory_id')

        if not city_id:
            return Response({"detail": "city_id is required"}, status=400)

        vendor_ids = []
        if vendor_id_param:
            vendor_ids = [int(v.strip()) for v in vendor_id_param.split(',') if v.strip().isdigit()]

        products = OPTProduct.objects.filter(
            region_settings__city_id=city_id,
            region_settings__is_active=True,
            region_settings__quantity__gt=0
        )

        if vendor_ids:
            products = products.filter(vendor_id__in=vendor_ids)

        if category_id:
            products = products.filter(sub_category__category_id=category_id)

        if subcategory_id:
            products = products.filter(sub_category_id=subcategory_id)

        products = products.order_by('-created_at').distinct()

        paginator = self.pagination_class()
        paginated_products = paginator.paginate_queryset(products, request, view=self)

        categories = Category.objects.filter(
            sub_category__products__in=products
        ).distinct()

        vendors = Vendor.objects.filter(
            products__region_settings__city_id=city_id,
            products__region_settings__is_active=True,
            products__region_settings__quantity__gt=0
        ).distinct()

        data = {
            'categories': MainCategorySerializer(categories, many=True, context={'city_id': city_id}).data,
            'vendors': MainVendorSerializer(vendors, many=True).data,
            'products': MainOPTProductSerializer(paginated_products, many=True, context={'city_id': city_id, 'request': request}).data,
        }

        return paginator.get_paginated_response(data)
    


class VendorProductsView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'vendor_id',
                openapi.IN_QUERY,
                description="ID продавца",
                type=openapi.TYPE_INTEGER,
                required=True
            ),
            openapi.Parameter(
                'city_id',
                openapi.IN_QUERY,
                description="ID города",
                type=openapi.TYPE_INTEGER,
                required=True
            )
        ]
    )
    def get(self, request):
        vendor_id = request.query_params.get('vendor_id')
        city_id = request.query_params.get('city_id')

        if not vendor_id or not city_id:
            return Response({'detail': 'vendor_id и city_id обязательны'}, status=400)

        # ❌ ID товаров, участвующих в условиях как обязательные
        excluded_product_ids = GiftCondition.objects.filter(
            group__city_id=city_id
        ).values_list('required_product_id', flat=True)

        # ✅ Товары без акций и без исключений
        products = OPTProduct.objects.filter(
            vendor_id=vendor_id,
            active=True
        ).exclude(
            id__in=excluded_product_ids
        ).filter(
            region_settings__city_id=city_id,
            region_settings__is_gift_product=False
        ).distinct()

        serializer = VendorProductGiftSerializer(
            products, many=True,
            context={'city_id': city_id, 'request': request}
        )
        return Response(serializer.data)