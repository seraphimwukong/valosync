"""岗位路由：/api/v1/posts"""

from core.routers import AppRouter

from .views import PostViewSet

router = AppRouter(trailing_slash=False)
router.register(r"", PostViewSet, basename="posts")

urlpatterns = router.urls
