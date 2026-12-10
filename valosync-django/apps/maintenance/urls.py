"""维修管理路由：/api/v1/maintenance/"""

from core.routers import AppRouter

from .views import MaintenanceOrderViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", MaintenanceOrderViewSet, basename="maintenance-order")

urlpatterns = [] + router.urls
