from django.contrib import admin

from .models import PrintTemplate


@admin.register(PrintTemplate)
class PrintTemplateAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "code", "name", "module", "biz_key", "is_deleted")
    list_filter = ("company_id", "is_deleted")
