from django.contrib import admin

from .models import ErpSyncLog


@admin.register(ErpSyncLog)
class ErpSyncLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "company_id",
        "system_code",
        "direction",
        "biz_type",
        "biz_id",
        "is_deleted",
    )
    list_filter = ("company_id", "is_deleted")
