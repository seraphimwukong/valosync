"""报表系统路由：/api/v1/report/

- GET  /providers            可用数据源（固定路径，必须排在 <biz> 之前）
- GET  /<biz>                汇总查询（biz 字母开头，见 views_ext）
- 报表定义 CRUD：GET / 、GET /{id}/form、POST /、PUT /{id}、DELETE /{id[,id]}（id 只能是数字）
"""

from django.urls import path, re_path

from core.routers import AppRouter

from .views import ReportDefinitionViewSet
from .views_ext import ReportProviderListView, ReportQueryView

router = AppRouter(trailing_slash=False)
router.register(r"", ReportDefinitionViewSet, basename="report-center")

urlpatterns = [
    path("providers", ReportProviderListView.as_view(), name="report-providers"),
    re_path(r"^(?P<biz>[A-Za-z][\w-]*)$", ReportQueryView.as_view(), name="report-query"),
] + router.urls
