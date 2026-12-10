"""维修管理查询条件（django-filter 白名单，只开放下面声明的参数）。"""

import django_filters
from django.db.models import Q

from .models import MaintenanceOrder


class MaintenanceOrderFilter(django_filters.FilterSet):
    keywords = django_filters.CharFilter(method="filter_keywords")
    status = django_filters.NumberFilter(field_name="status")

    class Meta:
        model = MaintenanceOrder
        fields: list[str] = []

    @staticmethod
    def filter_keywords(queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(Q(order_no__icontains=value) | Q(fault_desc__icontains=value))
