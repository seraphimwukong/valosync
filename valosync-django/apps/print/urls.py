"""打印模板路由：/api/v1/print/"""

from django.urls import path

from core.routers import AppRouter

from .views import PrintTemplateViewSet
from .views_ext import RenderTestView

router = AppRouter(trailing_slash=False)
router.register(r"", PrintTemplateViewSet, basename="print-template")

urlpatterns = [
    path("render-test", RenderTestView.as_view(), name="print-render-test"),
] + router.urls
