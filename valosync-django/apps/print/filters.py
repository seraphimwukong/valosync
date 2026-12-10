"""打印模板查询条件（django-filter 白名单，只开放下面声明的参数）。"""

import django_filters
from django.db.models import Q

from .models import PrintTemplate


class PrintTemplateFilter(django_filters.FilterSet):
    keywords = django_filters.CharFilter(method="filter_keywords")
    status = django_filters.NumberFilter(field_name="status")

    class Meta:
        model = PrintTemplate
        fields: list[str] = []

    @staticmethod
    def filter_keywords(queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(name__icontains=value) | Q(code__icontains=value) | Q(biz_key__icontains=value)
        )
