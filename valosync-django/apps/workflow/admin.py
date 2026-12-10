from django.contrib import admin

from .models import WorkflowDef


@admin.register(WorkflowDef)
class WorkflowDefAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "code", "name", "module", "biz_key", "is_deleted")
    list_filter = ("company_id", "is_deleted")
