"""工作流路由：/api/v1/workflow/"""

from django.urls import path

from core.routers import AppRouter

from .views import WorkflowDefViewSet
from .views_ext import WorkflowCallbackView

router = AppRouter(trailing_slash=False)
router.register(r"", WorkflowDefViewSet, basename="workflow-definition")

urlpatterns = [
    path("callback", WorkflowCallbackView.as_view(), name="workflow-callback"),
] + router.urls
