"""车辆管理路由：/api/v1/vehicle/"""

from core.routers import AppRouter

from .views import CarViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", CarViewSet, basename="vehicle-car")

urlpatterns = [] + router.urls
