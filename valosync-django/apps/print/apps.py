from django.apps import AppConfig


class PrintConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.print"
    label = "print"
    verbose_name = "打印模板"
