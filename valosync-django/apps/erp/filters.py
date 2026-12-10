"""ERP对接查询条件（django-filter 白名单，只开放下面声明的参数）。"""

import django_filters
from django.db.models import Q

from .models import ErpSyncLog


class ErpSyncLogFilter(django_filters.FilterSet):
    keywords = django_filters.CharFilter(method="filter_keywords")
    status = django_filters.NumberFilter(field_name="status")

    class Meta:
        model = ErpSyncLog
        fields: list[str] = []

    @staticmethod
    def filter_keywords(queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(biz_type__icontains=value)
            | Q(biz_id__icontains=value)
            | Q(system_code__icontains=value)
        )
