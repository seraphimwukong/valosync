"""公司管理路由：/api/v1/companies"""

from core.routers import AppRouter

from .views import CompanyViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", CompanyViewSet, basename="companies")

urlpatterns = router.urls
