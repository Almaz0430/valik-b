from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from .models import *
from vendor.models import *
from buyer.models import *
from product.models import *

class PhotoSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Photo
        fields = '__all__'

class ProjectSerializer(serializers.ModelSerializer):
    image = PhotoSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = '__all__'

class MissionRusSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Mission
        fields = ['number', 'description']

class MissionKazSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Mission
        fields = ['number', 'description_kaz']

class AdvantagesRusSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Advantages
        fields = ['description', 'logo']

class AdvantagesKazSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Advantages
        fields = ['description_kaz', 'logo']



######################
class LendingRusSerializer(serializers.ModelSerializer):
    mission = MissionRusSerializer(many=True, read_only=True)
    project = ProjectSerializer(many=True, read_only=True)
    advantages = AdvantagesRusSerializer(many=True, read_only=True)

    vendor_count = serializers.SerializerMethodField()
    buyer_count = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()
    project_count = serializers.SerializerMethodField()


    class Meta:
        model = Lending
        fields = ['title', 'description', 'image', 'mission', 'possibilities_title', 'possibilities_description', 'project', 'advantages', 'vendor_count', 'buyer_count', 'product_count', 'project_count']

    @extend_schema_field(serializers.IntegerField())
    def get_vendor_count(self, obj):
        count = Vendor.objects.all().count()
        print(f'Vendor count: {count}')
        return count
        
    @extend_schema_field(serializers.IntegerField())
    def get_buyer_count(self, obj):
        count = Buyer.objects.all().count()
        print(f'Buyer count: {count}')
        return count
    
    @extend_schema_field(serializers.IntegerField())    
    def get_product_count(self, obj):
        count = OPTProduct.objects.all().count()
        print(f'Product count: {count}')
        return count
    
    @extend_schema_field(serializers.IntegerField())
    def get_project_count(self, obj):
        count = Project.objects.all().count()
        print(f'Project count: {count}')
        return count
        


class LendingKazSerializer(serializers.ModelSerializer):
    mission = MissionKazSerializer(many=True, read_only=True)
    project = ProjectSerializer(many=True, read_only=True)
    advantages = AdvantagesKazSerializer(many=True, read_only=True)

    vendor_count = serializers.SerializerMethodField()
    buyer_count = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()
    project_count = serializers.SerializerMethodField()


    class Meta:
        model = Lending
        fields = ['title_kaz', 'description_kaz', 'image', 'mission', 'possibilities_title_kaz', 'possibilities_description_kaz', 'project', 'advantages', 'vendor_count', 'buyer_count', 'product_count', 'project_count']

    @extend_schema_field(serializers.IntegerField())
    def get_vendor_count(self, obj):
        count = Vendor.objects.all().count()
        print(f'Vendor count: {count}')
        return count
        
    @extend_schema_field(serializers.IntegerField())
    def get_buyer_count(self, obj):
        count = Buyer.objects.all().count()
        print(f'Buyer count: {count}')
        return count
        
    @extend_schema_field(serializers.IntegerField())
    def get_product_count(self, obj):
        count = OPTProduct.objects.all().count()
        print(f'Product count: {count}')
        return count
    
    @extend_schema_field(serializers.IntegerField())
    def get_project_count(self, obj):
        count = Project.objects.all().count()
        print(f'Project count: {count}')
        return count