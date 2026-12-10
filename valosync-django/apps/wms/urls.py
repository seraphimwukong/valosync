"""仓储管理路由：/api/v1/wms/"""

from core.routers import AppRouter

from .views import WarehouseViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", WarehouseViewSet, basename="wms-warehouse")

urlpatterns = [] + router.urls
