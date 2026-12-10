"""油料管理路由：/api/v1/fuel/"""

from core.routers import AppRouter

from .views import FuelCardViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", FuelCardViewSet, basename="fuel-card")

urlpatterns = [] + router.urls
