import django_filters
from sell.models import Order

class OrderFilter(django_filters.FilterSet):
    citi = django_filters.NumberFilter(field_name='citi_id')
    delevery_date = django_filters.DateFilter()

    class Meta:
        model = Order
        fields = ['citi', 'delevery_date']