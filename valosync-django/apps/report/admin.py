from django.contrib import admin

from .models import ReportDefinition


@admin.register(ReportDefinition)
class ReportDefinitionAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "biz", "name", "module", "dimensions", "is_deleted")
    list_filter = ("company_id", "is_deleted")
