from rest_framework import serializers
from vendor.serializers import VendorSerializer
from .models import *
from vendor.models import *
from buyer.models import *
from product.models import *

##############################

class SellVendorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ['id', 'name', 'minimum_order_amount']

class SellBuyerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Buyer
        fields = ['id', 'name', 'phone']
        ref_name = 'SellBuyer'

class SellProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = OPTProduct
        fields = '__all__'

    def get_image(self, obj):
        request = self.context.get('request')
        if obj.image and request:
            return request.build_absolute_uri(obj.image.url)
        return None

class SellCartProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = OPTProduct
        fields = ['id', 'name', 'price']

class SellCitySerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = ['id', 'name']


class SellShopSerializer(serializers.ModelSerializer):
    city = SellCitySerializer(read_only=True)
    class Meta:
        model = Shop
        fields = '__all__'

class SellFirmSerializer(serializers.ModelSerializer):
    class Meta:
        model = Firm
        fields = '__all__'

###############################


class PostSellProductSerializer(serializers.ModelSerializer):
    buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())
    product_original = serializers.PrimaryKeyRelatedField(queryset=OPTProduct.objects.all())
    region_settings = serializers.PrimaryKeyRelatedField(queryset=ProductRegionSettings.objects.all())
    skip_gift_check = serializers.BooleanField(default=False, write_only=True)
    quantity = serializers.IntegerField(min_value=1)

    class Meta:
        model = SellProduct
        fields = ['id', 'buyer', 'product_original', 'quantity', 'skip_gift_check', 'region_settings']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError("Количество должно быть минимум 1")
        return value

    def create(self, validated_data):
        skip_gift_check = validated_data.pop('skip_gift_check', False)
        instance = SellProduct.objects.create(**validated_data)
        instance._skip_gift_check = skip_gift_check
        return instance

class PutStatusSellProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellProduct
        fields = ['id', 'sign']

class ReturnSellProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellProduct
        fields = ['id', 'return_quantity']

class PutSellProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellProduct
        fields = ['id', 'quantity']

        def update(self, instance, validated_data):
            instance.quantity = validated_data.get('quantity', instance.quantity)
            instance.save()
            return instance

class VendorShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = ['id', 'name', 'minimum_order_amount']

class GetSellProductSerializer(serializers.ModelSerializer):
    vendor = VendorShortSerializer(read_only=True)  # Вот тут
    buyer = SellBuyerSerializer(read_only=True)
    product_original = SellProductSerializer(read_only=True)
    class Meta:
        model = SellProduct
        fields = '__all__'
        ref_name = 'GetSellProduct'

class Get4OrderSellProductSerializer(serializers.ModelSerializer):
    vendor = SellVendorSerializer(read_only=True)
    buyer = SellBuyerSerializer(read_only=True)
    product_original = SellProductSerializer(read_only=True)
    region_quantity = serializers.SerializerMethodField()
    class Meta:
        model = SellProduct
        fields = '__all__'
        ref_name = 'GetSellProduct'

    def get_region_quantity(self, obj):
        try:
            city = self.context.get('city')
            if not city:
                return None
            setting = ProductRegionSettings.objects.filter(
                product=obj.product_original,
                city=city
            ).first()
            return setting.quantity if setting else None
        except Exception as e:
            print(f"🔥 Ошибка region_quantity: {str(e)}")
            return None

class CitySellSerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = '__all__'


class PostOrderSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())
    firm = serializers.PrimaryKeyRelatedField(queryset=Firm.objects.all(), required=False, allow_null=True)
    shop = serializers.PrimaryKeyRelatedField(queryset=Shop.objects.all())
    sell_product = serializers.PrimaryKeyRelatedField(many=True, queryset=SellProduct.objects.all())

    class Meta:
        model = Order
        fields = ['vendor', 'buyer', 'sell_product', 'shop', 'firm', 'payment_type', 'delevery_date']

    def validate(self, attrs):
        vendor = attrs['vendor']
        sell_products = attrs['sell_product']

        total_amount_shop = sum([s.purchase_amount_price_shop for s in sell_products])

        if total_amount_shop < vendor.minimum_order_amount:
            raise serializers.ValidationError(
                f"Сумма заказа ({total_amount_shop} ₸) меньше минимальной суммы продавца ({vendor.minimum_order_amount} ₸)"
            )

        return attrs

    def create(self, validated_data):
        sell_products = validated_data.pop('sell_product')
        shop = validated_data.get('shop')
        city = shop.city if shop and shop.city else None
        validated_data['citi'] = city

        order = Order.objects.create(**validated_data)
        order.sell_product.set(sell_products)
        return order

class PaymentStatusOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['payment_status']

class OrderStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['order_status']


class GetOrderSerializer(serializers.ModelSerializer):
    vendor = SellVendorSerializer(read_only=True)
    buyer = SellBuyerSerializer(read_only=True)
    shop = SellShopSerializer(read_only=True)
    firm = SellFirmSerializer(read_only=True)
    citi = CitySellSerializer(read_only=True)

    sell_product = serializers.SerializerMethodField()  # ← только эта

    class Meta:
        model = Order
        fields = '__all__'

    def get_sell_product(self, obj):
        city = obj.shop.city if obj.shop else None
        request = self.context.get("request")  # 👈 обязательно пробрасывай request

        queryset = obj.sell_product.all()
        return Get4OrderSellProductSerializer(
            queryset,
            many=True,
            context={'city': city, 'request': request}  # 👈 request сюда
        ).data

class UpdateOrderSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())
    firm = serializers.PrimaryKeyRelatedField(queryset=Firm.objects.all())
    shop = serializers.PrimaryKeyRelatedField(queryset=Shop.objects.all())
    sell_product = serializers.PrimaryKeyRelatedField(many=True, queryset=SellProduct.objects.all())
    class Meta:
        model = Order
        fields = ['id', 'vendor', 'buyer', 'firm', 'shop','sell_product', 'payment_type', 'order_status', 'delevery_date']

class AddSellProductToOrderSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)

    def validate(self, data):
        try:
            self.order = Order.objects.get(id=data['order_id'])
        except Order.DoesNotExist:
            raise serializers.ValidationError("Order не найден.")

        try:
            self.product = OPTProduct.objects.get(id=data['product_id'])
        except OPTProduct.DoesNotExist:
            raise serializers.ValidationError("Товар не найден.")

        return data

    def create(self, validated_data):
        order = self.order
        product = self.product
        quantity = validated_data['quantity']

        region_settings = ProductRegionSettings.objects.filter(product=product).order_by('id').first()
        if not region_settings:
            raise ValidationError("Не найден region_settings для продукта")

        sell_product = SellProduct.objects.create(
            vendor=product.vendor,
            buyer=order.buyer,
            product_original=product,
            region_settings=region_settings,  # 👈 ОБЯЗАТЕЛЬНО!
            quantity=quantity,
            sign=False
        )

        order.sell_product.add(sell_product)
        order.save()

        return sell_product
#########################

class PostRouteSheetSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    courier_car = serializers.PrimaryKeyRelatedField(queryset=CourierCar.objects.all())
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.all(), many=True)
    class Meta:
        model = RouteSheet
        fields = ['vendor', 'employee', 'courier_car', 'order', 'delivery_date']

class PutEmployeeRouteSheetSerializer(serializers.ModelSerializer):
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    class Meta:
        model = RouteSheet
        fields = ['id', 'employee']

class PutOrderRouteSheetSerializer(serializers.ModelSerializer):
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.all(), many=True)
    class Meta:
        model = RouteSheet
        fields = ['id', 'order']


class GetRouteSheetSerializer(serializers.ModelSerializer):
    order = GetOrderSerializer(many=True, read_only=True)
    class Meta:
        model = RouteSheet
        fields = '__all__'

class WarehouseRouteSheetSerializer(serializers.ModelSerializer):
    courier_car = serializers.SerializerMethodField()

    class Meta:
        model = RouteSheet
        fields = ['id', 'delivery_date', 'courier_car']

    def get_courier_car(self, obj):
        return {
            "id": obj.courier_car.id,
            "model": obj.courier_car.car_model,
            "number": obj.courier_car.car_number
        }
    
class WarehouseProductSummarySerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    product_name = serializers.CharField()
    total_quantity = serializers.IntegerField()

class WarehouseRouteSheetSummarySerializer(serializers.Serializer):
    courier_car = serializers.DictField()
    delivery_date = serializers.DateField()
    products = WarehouseProductSummarySerializer(many=True)

class PutRedyWarehouseRouteSheetSerializer(serializers.ModelSerializer):
    class Meta:
        model = RouteSheet
        fields = ['id', 'redy']

############################
class VendorProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendor
        fields = '__all__'
        ref_name = 'SellVendor'

class BuyerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Buyer
        fields = '__all__'
        ref_name = 'SellBuyer'

class DocDownloadSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    class Meta:
        model = DocDownload
        fields = '__all__'

class DocSerializer(serializers.ModelSerializer):
    vendor = VendorSerializer(read_only=True)
    buyer = BuyerSerializer(read_only=True)
    document = DocDownloadSerializer(read_only=True)
    class Meta:
        model = Doc
        fields = '__all__'

class VendorDocSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())
    document = serializers.PrimaryKeyRelatedField(queryset=DocDownload.objects.all())
    class Meta:
        model = Doc
        fields = ['id', 'vendor', 'buyer', 'document', 'vendor_signed', 'vendor_cms']

class BuyerDocSerializer(serializers.ModelSerializer):
    vendor = serializers.PrimaryKeyRelatedField(queryset=Vendor.objects.all())
    document = serializers.PrimaryKeyRelatedField(queryset=DocDownload.objects.all())
    buyer = serializers.PrimaryKeyRelatedField(queryset=Buyer.objects.all())

    class Meta:
        model = Doc
        fields = ['id', 'vendor', 'buyer', 'document', 'buyer_cms', 'buyer_signed']

class SigexSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doc
        fields = ['id', 'sigex_id']


class InvoiceOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['id', 'vendor','total_amount', 'total_amount_shop', 'total_amount_commission', 'created_at', 'delevery_date']

class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = '__all__'