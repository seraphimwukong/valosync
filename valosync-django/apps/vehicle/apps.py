from django.apps import AppConfig


class VehicleConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.vehicle"
    label = "vehicle"
    verbose_name = "车辆管理"

    def ready(self):
        # 向报表系统注册数据源（core.report_registry），报表模块不直接 import 本模块
        from . import report_providers  # noqa: F401
