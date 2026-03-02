from rest_framework import serializers
from .models import *
from vendor.models import *

class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = '__all__'
        ref_name = 'Country'

class DistrictSerializer(serializers.ModelSerializer):
    class Meta:
        model = District
        fields = '__all__'

class CitySerializer(serializers.ModelSerializer):
    districts = DistrictSerializer(many=True, read_only=True)
    class Meta:
        model = City
        fields = '__all__'


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCategory
        fields = '__all__'

class CategorySerializer(serializers.ModelSerializer):
    sub_category = SubCategorySerializer(many=True, read_only=True)
    class Meta:
        model = Category
        fields = '__all__'

class VendorProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ['email', 'name', 'id', 'phone', 'address', 'city']

class SerProductRegionSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRegionSettings
        fields = ['id', 'city', 'price', 'price_shop', 'commission', 'measurement_type', 'quantity', 'is_active', 'min_order_amount_for_gift']

class OPTProductSerializer(serializers.ModelSerializer):
    sub_category = serializers.PrimaryKeyRelatedField(queryset=SubCategory.objects.all())
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    region_settings = SerProductRegionSettingsSerializer(many=True, read_only=True)
    class Meta:
        model = OPTProduct
        fields = ['id', 'sub_category', 'vendor', 'bar_code', 'name', 'description', 'image', 'roz_cof', 'created_at', 'country', 'region_settings']


class OPTProductVendorSerializer(serializers.ModelSerializer):
    sub_category = SubCategorySerializer(read_only=True)
    country = CountrySerializer(read_only=True)

    class Meta:
        model = OPTProduct
        fields = '__all__'

class OPTProductGetSerializer(serializers.ModelSerializer):
    sub_category = serializers.PrimaryKeyRelatedField(queryset=SubCategory.objects.all())
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    country = serializers.PrimaryKeyRelatedField(queryset=Country.objects.all())

    class Meta:
        model = OPTProduct
        fields = '__all__'


class OPTProductPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = OPTProduct
        fields = ['id', 'image']
        

class ProductUpdateItemSerializer(serializers.Serializer):
    bar_code = serializers.CharField()
    quantity = serializers.IntegerField(required=False)
    measurement_type = serializers.CharField(required=False)
    price = serializers.DecimalField(required=False, max_digits=10, decimal_places=2)

class BulkUpdateProductSerializer(serializers.Serializer):
    vendor_id = serializers.IntegerField()
    city_id = serializers.IntegerField()
    updates = ProductUpdateItemSerializer(many=True)

    def validate_updates(self, value):
        for item in value:
            if 'bar_code' not in item:
                raise serializers.ValidationError("Каждый элемент должен содержать bar_code")
            if not any(key in item for key in ['quantity', 'measurement_type', 'price']):
                raise serializers.ValidationError("Нужно указать хотя бы quantity, measurement_type или price")
        return value

# class ProductRegionSettingsSerializer(serializers.ModelSerializer):
#     city = serializers.PrimaryKeyRelatedField(queryset=City.objects.all())
#     product = serializers.PrimaryKeyRelatedField(queryset=OPTProduct.objects.all())
#     class Meta:
#         model = ProductRegionSettings
#         fields = ['id', 'city', 'product', 'price', 'measurement_type', 'quantity', 'is_active', 'min_order_amount_for_gift']


class GiftConditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = GiftCondition
        fields = '__all__'

class GiftConditionInnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = GiftCondition
        fields = ['required_product', 'required_quantity']


class GiftConditionGroupUpdateSerializer(serializers.ModelSerializer):
    conditions = GiftConditionInnerSerializer(many=True)
    city_id = serializers.PrimaryKeyRelatedField(queryset=City.objects.all(), source='city', write_only=True)
    
    class Meta:
        model = GiftConditionGroup
        fields = [
            'vendor',
            'city_id',
            'gift_product',
            'start_date',
            'finish_date',
            'active',
            'conditions'
        ]

    def update(self, instance, validated_data):
            conditions_data = validated_data.pop('conditions', [])
            instance.vendor = validated_data.get('vendor', instance.vendor)
            instance.city = validated_data.get('city', instance.city)
            instance.gift_product = validated_data.get('gift_product', instance.gift_product)
            instance.start_date = validated_data.get('start_date', instance.start_date)
            instance.finish_date = validated_data.get('finish_date', instance.finish_date)
            instance.active = validated_data.get('active', instance.active)
            instance.save()

            # DEBUG вывод
            print("📋 Удаляем старые условия и добавляем новые:")
            print("➡️ Новые условия:", conditions_data)

            # Удаляем старые и добавляем новые
            instance.conditions.all().delete()

            for cond_data in conditions_data:
                # Если это OrderedDict, то всё ок, если объект — вызываем .data
                if isinstance(cond_data, dict):
                    data = cond_data
                else:
                    data = cond_data.data if hasattr(cond_data, 'data') else dict(cond_data)

                GiftCondition.objects.create(group=instance, **data)

            # Обновим активность и флаг подарка
            instance.update_active_by_date()

            return instance
    


class GiftConditionGroupSerializer(serializers.ModelSerializer):
    city = serializers.CharField(source='city.name', read_only=True)
    city_id = serializers.IntegerField(source='city.id', read_only=True)

    class Meta:
        model = GiftConditionGroup
        fields = '__all__'


class GiftConditionItemSerializer(serializers.Serializer):
    required_product = serializers.IntegerField()
    required_quantity = serializers.IntegerField()

class GiftConditionCreateSerializer(serializers.Serializer):
    gift_product = serializers.PrimaryKeyRelatedField(queryset=OPTProduct.objects.all())
    city_id = serializers.IntegerField()
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    start_date = serializers.DateField(required=False)
    finish_date = serializers.DateField(required=False)
    conditions = GiftConditionItemSerializer(many=True)

    def create(self, validated_data):
        vendor = validated_data['vendor']
        city = City.objects.get(pk=validated_data['city_id'])
        gift_product = validated_data['gift_product']
        start_date = validated_data.get('start_date')
        finish_date = validated_data.get('finish_date')

        group, created = GiftConditionGroup.objects.get_or_create(
            vendor=vendor,
            city=city,
            gift_product=gift_product,
            defaults={
                'start_date': start_date,
                'finish_date': finish_date,
                'active': True
            }
        )

        if not created:
            raise serializers.ValidationError("Группа с таким подарочным товаром уже существует в этом городе для данного вендора.")

        for cond in validated_data['conditions']:
            GiftCondition.objects.create(
                group=group,
                required_product=OPTProduct.objects.get(pk=cond['required_product']),
                required_quantity=cond['required_quantity']
            )

        return group


class GiftConditionNestedSerializer(serializers.ModelSerializer):
    required_product = OPTProductSerializer(read_only=True)

    class Meta:
        model = GiftCondition
        fields = ['required_product', 'required_quantity']

class GiftConditionGroupWithConditionsSerializer(serializers.ModelSerializer):
    gift_product = OPTProductSerializer(read_only=True)
    city = serializers.CharField(source='city.name', read_only=True)
    city_id = serializers.IntegerField(source='city.id', read_only=True)
    conditions = GiftConditionNestedSerializer(many=True, read_only=True)

    class Meta:
        model = GiftConditionGroup
        fields = '__all__'


class DeliveryDaySerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    day_name = serializers.CharField(source='day_of_week.__str__', read_only=True)

    class Meta:
        model = DeliveryDay
        fields = ['id', 'vendor', 'district', 'district_name', 'day_of_week', 'day_name']

class DeliveryDayBulkCreateSerializer(serializers.Serializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    district = serializers.PrimaryKeyRelatedField(queryset=District.objects.all())
    day_of_week = serializers.PrimaryKeyRelatedField(
        queryset=DayOfWeek.objects.all(), many=True
    )

    class Meta:
        model = DeliveryDay
        fields = ['id', 'vendor', 'district', 'day_of_week']

    def create(self, validated_data):
        day_of_week_data = validated_data.pop('day_of_week')
        vendor = validated_data['vendor']
        district = validated_data['district']

        delivery_day, _ = DeliveryDay.objects.get_or_create(
            vendor=vendor,
            district=district
        )
        delivery_day.day_of_week.set(day_of_week_data)
        return delivery_day
    
class ProductSerRegionSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductRegionSettings
        fields = [
            'id', 'city', 'price', 'price_shop', 'commission',
            'measurement_type', 'quantity', 'is_active', 'min_order_amount_for_gift'
        ]

class OPTProductCitySerializer(serializers.ModelSerializer):
    region_settings = serializers.SerializerMethodField()

    class Meta:
        model = OPTProduct
        fields = [
            'id', 'sub_category', 'vendor', 'bar_code', 'name', 'description', 'image',
            'roz_cof', 'active', 'created_at', 'country', 'region_settings'
        ]

    def get_region_settings(self, obj):
        city_id = self.context.get('city_id')
        settings = obj.region_settings.filter(city_id=city_id)
        return ProductSerRegionSettingsSerializer(settings, many=True).data

class GiftConditionByCitySerializer(serializers.ModelSerializer):
    gift_product = serializers.SerializerMethodField()
    required_product = serializers.SerializerMethodField()
    city = serializers.CharField(source='city.name', read_only=True)
    city_id = serializers.IntegerField(source='city.id', read_only=True)

    class Meta:
        model = GiftCondition
        fields = [
            'id', 'gift_product', 'required_product',
            'required_quantity', 'city', 'city_id', 'group'
        ]

    def get_gift_product(self, obj):
        city_id = self.context.get('city_id')
        return OPTProductCitySerializer(obj.gift_product, context={'city_id': city_id}).data

    def get_required_product(self, obj):
        city_id = self.context.get('city_id')
        return OPTProductCitySerializer(obj.required_product, context={'city_id': city_id}).data