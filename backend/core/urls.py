from django.urls import path

from core import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("search/", views.search, name="search"),
    path("settings/", views.settings_page, name="settings"),
    path("monitoring/", views.monitoring, name="monitoring"),
    path("notifications/<int:notification_id>/read/", views.read_notification, name="read_notification"),
    path("notifications/read-all/", views.read_all_notifications, name="read_all_notifications"),
]
