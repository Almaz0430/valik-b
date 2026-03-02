from rest_framework import serializers
from .models import *
from vendor.models import *
from .serializers import *
from drf_yasg.utils import swagger_serializer_method


class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = '__all__'
        ref_name = 'Country'

# class RozProductSerSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = RozProduct
#         fields = '__all__'
#         ref_name = 'RozProduct'

class ProductRegionSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRegionSettings
        fields = ['id', 'city', 'price', 'measurement_type', 'quantity', 'is_active', 'min_order_amount_for_gift']

class PostProductRegionSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRegionSettings
        fields = ['id','product', 'city', 'price', 'measurement_type', 'quantity', 'is_active', 'min_order_amount_for_gift']
    
class OPTProductGifSerializer(serializers.ModelSerializer):
    class Meta:
        model = OPTProduct
        fields = ['id', 'name', 'bar_code', 'image']

class GiftConditiondSerSerializer(serializers.ModelSerializer):
    gift_product = OPTProductGifSerializer(read_only=True)
    required_product = OPTProductGifSerializer(read_only=True)
    class Meta:
        model = GiftCondition
        fields = ['id', 'gift_product', 'required_product', 'required_quantity']

class GiftProductSerializer(serializers.ModelSerializer):
    gift_conditions = GiftConditiondSerSerializer(many=True, read_only=True)
    vendor = VendorProductSerializer(read_only=True)
    class Meta:
        model = OPTProduct
        fields = '__all__'

class SubCategorySerSerializer(serializers.ModelSerializer):
    category = serializers.StringRelatedField()
    # opt_product = OPTProductSerSerializer(many=True, read_only=True, source='products')
    class Meta:
        model = SubCategory
        fields = ['id', 'opt_product']

class GetProductRegionSettingsSerializer(serializers.ModelSerializer):
    city = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = ProductRegionSettings
        fields = [
            'id', 'city', 'price', 'price_shop', 'commission',
            'measurement_type', 'quantity', 'is_active',
            'min_order_amount_for_gift', 'is_gift_product'
        ]
    
class RegionSettingsShortSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source='city.name', read_only=True)

    class Meta:
        model = ProductRegionSettings
        fields = ['id', 'city', 'city_name', 'price', 'price_shop', 'commission', 'measurement_type', 'quantity', 'is_active']

class RequiredOPTProductWithRegionSerializer(serializers.ModelSerializer):
    region_settings = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    class Meta:
        model = OPTProduct
        fields = ['id', 'name', 'bar_code', 'image', 'description', 'region_settings']

    def get_region_settings(self, obj):
        city_id = self.context.get('city_id')
        if city_id:
            setting = obj.region_settings.filter(city_id=city_id).first()
            if setting:
                return GetProductRegionSettingsSerializer(setting).data
        return None

    def get_image(self, obj):
        print("DEBUG context in get_image:", self.context)
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None

class GiftConditionOPTProductSerializer(serializers.ModelSerializer):
    required_product = serializers.SerializerMethodField()

    class Meta:
        model = GiftCondition
        fields = ['id', 'required_product', 'required_quantity']

    def get_required_product(self, obj):
        city_id = self.context.get('city_id')
        request = self.context.get('request')
        
        serializer = RequiredOPTProductWithRegionSerializer(
            obj.required_product,
            context={
                'city_id': city_id,
                'request': request  # 👈 без этого image будет относительный
            }
        )
        return serializer.data

class GiftConditionOPTProductGroupSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source='city.name', read_only=True)
    conditions = serializers.SerializerMethodField()

    class Meta:
        model = GiftConditionGroup
        fields = ['id', 'city', 'city_name', 'start_date', 'finish_date', 'active', 'conditions']

    def get_conditions(self, obj):
        city_id = self.context.get('city_id')
        request = self.context.get('request')

        return GiftConditionOPTProductSerializer(
            obj.conditions.all(),
            many=True,
            context={'city_id': city_id, 'request': request}
        ).data

class GetOPTProductSerializer(serializers.ModelSerializer):
    vendor = VendorProductSerializer(read_only=True)
    sub_category = SubCategorySerializer(read_only=True)
    country = CountrySerializer(read_only=True)
    region_settings = serializers.SerializerMethodField()
    gift_conditions = serializers.SerializerMethodField()  # 👈 Добавляем поле

    class Meta:
        model = OPTProduct
        fields = '__all__'

    def get_region_settings(self, obj):
        city_id = self.context.get('city_id')
        if city_id:
            setting = obj.region_settings.filter(city_id=city_id).first()
            if setting:
                return GetProductRegionSettingsSerializer(setting).data
            return None
        return GetProductRegionSettingsSerializer(obj.region_settings.all(), many=True).data

    @swagger_serializer_method(serializer_or_field=GiftConditionOPTProductGroupSerializer)
    def get_gift_conditions(self, obj):
        city_id = self.context.get('city_id')
        request = self.context.get('request')
        
        if not city_id:
            return None

        group = obj.gift_condition_groups.filter(city_id=city_id, active=True).first()
        if group:
            return GiftConditionOPTProductGroupSerializer(
                group,
                context={'city_id': city_id, 'request': request}  # 👈 ВАЖНО
            ).data
        return None

class OPTProductSerSerializer(serializers.ModelSerializer):
    vendor = VendorProductSerializer(read_only=True)
    region_settings = serializers.SerializerMethodField()
    is_gift = serializers.SerializerMethodField()

    class Meta:
        model = OPTProduct
        fields = '__all__'

    @swagger_serializer_method(serializer_or_field=GetProductRegionSettingsSerializer)
    def get_region_settings(self, obj):
        city_id = self.context.get('city_id')
        if city_id:
            setting = obj.region_settings.filter(city_id=city_id).first()
            if setting:
                return GetProductRegionSettingsSerializer(setting).data
            return None
        return GetProductRegionSettingsSerializer(obj.region_settings.all(), many=True).data

    def get_is_gift(self, obj):
        city_id = self.context.get('city_id')
        if not city_id:
            return False

        return GiftConditionGroup.objects.filter(
            city_id=city_id,
            gift_product=obj,
            active=True
        ).exists()
    
class ActiveOPTProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = OPTProduct
        fields = ['id', 'active']
        ref_name = 'ActiveOPTProductSerializer'


#################################

class MainProductRegionSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRegionSettings
        fields = ['id', 'city', 'price', 'price_shop', 'commission', 'quantity', 'is_active', 'is_gift_product']

class MainOPTProductSerializer(serializers.ModelSerializer):
    region_settings = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()
    gift_info = serializers.SerializerMethodField()

    class Meta:
        model = OPTProduct
        fields = ['id', 'name', 'description', 'image', 'sub_category', 'vendor', 'region_settings', 'gift_info']

    def get_region_settings(self, obj):
        city_id = self.context.get('city_id')
        settings = obj.region_settings.filter(city_id=city_id, is_active=True, quantity__gt=0)
        return MainProductRegionSettingsSerializer(settings, many=True).data

    def get_image(self, obj):
        request = self.context.get('request')
        if obj.image and hasattr(obj.image, 'url'):
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_gift_info(self, obj):
        city_id = self.context.get('city_id')
        if not city_id:
            return None

        group = GiftConditionGroup.objects.filter(
            gift_product=obj,
            city_id=city_id,
            active=True
        ).first()

        if not group:
            return None

        return {
            "start_date": group.start_date,
            "finish_date": group.finish_date,
            "required_conditions": [
                {
                    "product_id": cond.required_product.id,
                    "product_name": cond.required_product.name,
                    "quantity": cond.required_quantity
                }
                for cond in group.conditions.all()
            ]
        }

class MainVendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ['id', 'name']

class MainSubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCategory
        fields = ['id', 'name', 'category']

class MainCategorySerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'subcategories']

    def get_subcategories(self, obj):
        city_id = self.context.get('city_id')
        return MainSubCategorySerializer(
            obj.sub_category.filter(
                products__region_settings__city_id=city_id,
                products__region_settings__is_active=True,
                products__region_settings__quantity__gt=0
            ).distinct(),
            many=True
        ).data
    

class VendorProductRegionSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRegionSettings
        fields = [
            'id', 'city', 'price', 'price_shop', 'commission',
            'quantity', 'is_active', 'is_gift_product'
        ]

class VendorProductGiftSerializer(serializers.ModelSerializer):
    region_settings = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    class Meta:
        model = OPTProduct
        fields = [
            'id', 'name', 'description', 'image',
            'sub_category', 'vendor', 'region_settings'
        ]

    def get_region_settings(self, obj):
        city_id = self.context.get('city_id')
        settings = obj.region_settings.filter(
            city_id=city_id,
            is_gift_product=False,
            is_active=True
        )
        return VendorProductRegionSettingsSerializer(settings, many=True).data

    def get_image(self, obj):
        request = self.context.get('request')
        if obj.image and hasattr(obj.image, 'url'):
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None