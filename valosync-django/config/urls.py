"""Django 项目 URL 路由配置。

沿用 youlai 的 /api/v1/<资源> 前缀；新增集团化接口与健康检查。
9 个业务模块统一挂在 /api/v1/<name>/（带不带结尾斜杠都可以）。
"""

from django.conf import settings
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

BUSINESS_MODULES = (
    "hrms",
    "wms",
    "vehicle",
    "fuel",
    "maintenance",
    "report",
    "print",
    "workflow",
    "erp",
)


def handler404(request, exception):
    return JsonResponse({"code": "C0113", "msg": "接口不存在", "data": None}, status=404)


def handler500(request):
    """非 DRF 视图的未捕获异常：只返回通用提示，堆栈只进服务端日志。"""
    return JsonResponse(
        {"code": "B0001", "msg": "系统执行出错", "data": None},
        status=500,
        json_dumps_params={"ensure_ascii": False},
    )


def handler403(request, exception=None):
    return JsonResponse(
        {"code": "A0300", "msg": "访问被拒绝", "data": None},
        status=403,
        json_dumps_params={"ensure_ascii": False},
    )


def handler400(request, exception=None):
    return JsonResponse(
        {"code": "A0400", "msg": "请求无效", "data": None},
        status=400,
        json_dumps_params={"ensure_ascii": False},
    )


def healthz(request):
    """健康检查：只返回状态，不暴露版本/环境信息。"""
    checks = {"db": "ok", "redis": "ok"}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        checks["db"] = "down"
    try:
        from django_redis import get_redis_connection

        get_redis_connection("default").ping()
    except Exception:
        checks["redis"] = "down"
    ok = all(v == "ok" for v in checks.values())
    return JsonResponse(
        {"code": "00000" if ok else "B0001", "msg": "ok" if ok else "degraded", "data": checks},
        status=200 if ok else 503,
    )


_docs = (
    [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path(
            "api/docs/swagger/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
        path("api/docs/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    ]
    if settings.API_DOCS_ENABLED
    else []
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/healthz", healthz, name="healthz"),
    *_docs,
    re_path(r"^api/v1/auth/?", include("apps.auth.urls")),
    re_path(r"^api/v1/codegen/?", include("apps.codegen.urls")),
    re_path(r"^api/v1/files/?", include("apps.file.urls")),
    # ---- 集团化：集团 / 公司 / 岗位 ----
    re_path(r"^api/v1/tenant-groups/?", include("apps.system.tenant.urls")),
    re_path(r"^api/v1/companies/?", include("apps.system.company.urls")),
    re_path(r"^api/v1/posts/?", include("apps.system.post.urls")),
    # ---- 系统设置（youlai 原有） ----
    re_path(r"^api/v1/users/?", include("apps.system.users.urls")),
    re_path(r"^api/v1/roles/?", include("apps.system.roles.urls")),
    re_path(r"^api/v1/menus/?", include("apps.system.menus.urls")),
    re_path(r"^api/v1/forms/?", include("apps.system.form.urls")),
    re_path(r"^api/v1/depts/?", include("apps.system.dept.urls")),
    re_path(r"^api/v1/dicts/?", include("apps.system.dicts.urls")),
    re_path(r"^api/v1/configs/?", include("apps.system.configs.urls")),
    re_path(r"^api/v1/notices/?", include("apps.system.notices.urls")),
    re_path(r"^api/v1/logs/?", include("apps.system.logs.urls")),
    re_path(r"^api/v1/login-logs/?", include("apps.system.logs.login_urls")),
    re_path(r"^api/v1/security-logs/?", include("apps.system.logs.security_urls")),
    re_path(r"^api/v1/analytics/?", include("apps.analytics.urls")),
    re_path(r"^api/v1/realtime/?", include("apps.message.urls")),
    # ---- 9 个预留业务模块 ----
    *[re_path(rf"^api/v1/{name}/?", include(f"apps.{name}.urls")) for name in BUSINESS_MODULES],
]
