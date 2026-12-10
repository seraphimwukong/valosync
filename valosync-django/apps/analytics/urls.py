"""统计模块路由配置。"""

from django.urls import path

from .views import UserSummaryView, VisitSummaryView, VisitTrendView

urlpatterns = [
    path("visits/summary", VisitSummaryView.as_view(), name="analytics-visit-summary"),
    path("visits/trend", VisitTrendView.as_view(), name="analytics-visit-trend"),
    path("users/summary", UserSummaryView.as_view(), name="analytics-user-summary"),
]
