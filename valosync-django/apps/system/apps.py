"""系统管理-apps.py应用配置。"""

from django.apps import AppConfig


class SystemConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.system"
    label = "system"

    def ready(self):
        import core.openapi  # noqa: F401  注册 drf-spectacular 扩展

        from . import checks, signals  # noqa: F401
