from django.contrib import admin

from .models import FuelCard


@admin.register(FuelCard)
class FuelCardAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "card_no", "supplier", "car_id", "balance", "is_deleted")
    list_filter = ("company_id", "is_deleted")
