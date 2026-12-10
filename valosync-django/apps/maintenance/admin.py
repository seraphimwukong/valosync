from django.contrib import admin

from .models import MaintenanceOrder


@admin.register(MaintenanceOrder)
class MaintenanceOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "order_no", "car_id", "fault_desc", "amount", "is_deleted")
    list_filter = ("company_id", "is_deleted")
