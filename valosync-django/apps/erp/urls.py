"""ERP对接路由：/api/v1/erp/"""

from core.routers import AppRouter

from .views import ErpSyncLogViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", ErpSyncLogViewSet, basename="erp-sync")

urlpatterns = [] + router.urls
