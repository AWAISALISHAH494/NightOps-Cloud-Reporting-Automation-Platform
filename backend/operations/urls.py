from django.urls import path

from .auth_views import (
    CurrentUserView,
    csrf_token_view,
    login_view,
    logout_view,
)
from .views import (
    DashboardOverviewView,
    DatabaseHealthView,
    ExecutionHistoryDetailView,
    ExecutionHistoryListView,
    ReportDetailView,
    ReportListView,
)

urlpatterns = [
    path("auth/csrf/", csrf_token_view, name="auth-csrf"),
    path("auth/me/", CurrentUserView.as_view(), name="auth-me"),
    path("auth/login/", login_view, name="auth-login"),
    path("auth/logout/", logout_view, name="auth-logout"),

    path("health/", DatabaseHealthView.as_view(), name="api-health"),
    path("dashboard/overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),

    path("reports/", ReportListView.as_view(), name="report-list"),
    path("reports/<str:report_date>/", ReportDetailView.as_view(), name="report-detail"),

    path("executions/", ExecutionHistoryListView.as_view(), name="execution-list"),
    path("executions/<int:pk>/", ExecutionHistoryDetailView.as_view(), name="execution-detail"),
]
