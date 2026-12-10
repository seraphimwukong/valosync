from django.contrib import admin

from .models import Car


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company_id",
        "plate_no",
        "vin",
        "brand_model",
        "vehicle_type",
        "is_deleted",
    )
    list_filter = ("company_id", "is_deleted")
