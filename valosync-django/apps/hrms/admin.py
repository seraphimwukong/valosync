from django.contrib import admin

from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("id", "company_id", "user_id", "emp_no", "name", "mobile", "is_deleted")
    list_filter = ("company_id", "is_deleted")
