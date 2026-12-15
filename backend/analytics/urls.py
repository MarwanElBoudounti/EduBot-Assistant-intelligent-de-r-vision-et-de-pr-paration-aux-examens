from django.urls import path

from analytics.views import dashboard

app_name = "analytics"

urlpatterns = [
    path("", dashboard, name="dashboard"),
]
