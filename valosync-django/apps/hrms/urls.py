"""人力资源路由：/api/v1/hrms/"""

from core.routers import AppRouter

from .views import EmployeeViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", EmployeeViewSet, basename="hrms-employee")

urlpatterns = [] + router.urls
