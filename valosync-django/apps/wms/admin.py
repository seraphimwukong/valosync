from django.contrib import admin

from .models import Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "code", "name", "address", "manager_user_id", "is_deleted")
    list_filter = ("company_id", "is_deleted")
