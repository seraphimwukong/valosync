"""安全日志路由：/api/v1/security-logs"""

from core.routers import AppRouter

from .views import SecurityLogViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", SecurityLogViewSet, basename="security-logs")

urlpatterns = router.urls
