from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from .models import *

class CountryResource(resources.ModelResource):
    class Meta:
        model = Country

@admin.register(Country)
class CountryAdmin(ImportExportModelAdmin):
    resource_class = CountryResource
    list_display = ('name',)
    search_fields = ('name',)

class CityResource(resources.ModelResource):
    class Meta:
        model = City

@admin.register(City)
class CityAdmin(ImportExportModelAdmin):
    resource_class = CityResource
    list_display = ('name',)
    search_fields = ('name',)

class CategoryResource(resources.ModelResource):
    class Meta:
        model = Category

@admin.register(Category)
class CategoryAdmin(ImportExportModelAdmin):
    resource_class = CategoryResource
    list_display = ('name',)
    search_fields = ('name',)

class SubCategoryResource(resources.ModelResource):
    class Meta:
        model = SubCategory

@admin.register(SubCategory)
class SubCategoryAdmin(ImportExportModelAdmin):
    resource_class = SubCategoryResource
    list_display = ('name', 'category')  # Показывать имя и категорию
    search_fields = ('name', 'category__name')  # Поиск по имени и имени категории


class OPTProductResource(resources.ModelResource):
    class Meta:
        model = OPTProduct
        import_id_fields = ('bar_code',)
        fields = (
            'bar_code',
            'name',
        )

# @admin.register(OPTProduct)
# class OPTProductAdmin(ImportExportModelAdmin):
#     resource_class = OPTProductResource
#     list_display = ['bar_code', 'name', 'price', 'quantity']
#     search_fields = ['bar_code', 'name']
    
@admin.register(GiftConditionGroup)
class GiftConditionGroupAdmin(admin.ModelAdmin):
    list_display = ['id', 'vendor', 'city', 'gift_product', 'active', 'start_date', 'finish_date']    
admin.site.register(GiftCondition)
admin.site.register(District)
admin.site.register(DayOfWeek)
admin.site.register(ProductRegionSettings)
admin.site.register(DeliveryDay)
admin.site.register(OPTProduct)
admin.site.register(GiftConditionLog)