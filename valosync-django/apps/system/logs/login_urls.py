"""登录日志路由：/api/v1/login-logs"""

from core.routers import AppRouter

from .views import LoginLogViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", LoginLogViewSet, basename="login-logs")

urlpatterns = router.urls
