"""集团管理路由：/api/v1/tenant-groups"""

from core.routers import AppRouter

from .views import TenantGroupViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", TenantGroupViewSet, basename="tenant-groups")

urlpatterns = router.urls
