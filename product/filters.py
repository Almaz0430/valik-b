from django_filters import rest_framework as filters
from .models import *
from django.db.models import Q
import django_filters

# 🔍 Общий поиск
class GlobalProductSearchFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_by_search')
    city_id = django_filters.NumberFilter(method='filter_by_city')

    class Meta:
        model = OPTProduct
        fields = []

    def filter_by_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(bar_code=value)
        )

    def filter_by_city(self, queryset, name, value):
        return queryset.filter(region_settings__city_id=value)

# 🔍 Поиск по вендору
class VendorProductSearchFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_by_search')
    city_id = django_filters.NumberFilter(method='filter_by_city')

    class Meta:
        model = OPTProduct
        fields = []

    def filter_by_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(bar_code=value)
        )

    def filter_by_city(self, queryset, name, value):
        return queryset.filter(region_settings__city_id=value)
    
class NumberInFilter(django_filters.BaseInFilter, django_filters.NumberFilter):
    pass


class OPTProductFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='filter_by_search')
    category = django_filters.NumberFilter(field_name='sub_category__category_id', lookup_expr='exact')
    sub_category = django_filters.ModelChoiceFilter(queryset=SubCategory.objects.all())
    vendor_id = filters.BaseInFilter(field_name='vendor_id', lookup_expr='in')
    city_id = django_filters.NumberFilter(method='filter_by_city')

    class Meta:
        model = OPTProduct
        fields = ['search', 'category', 'sub_category', 'vendor_id', 'city_id']

    def filter_by_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(bar_code=value)
        )

    def filter_by_city(self, queryset, name, value):
        return queryset.filter(region_settings__city_id=value)