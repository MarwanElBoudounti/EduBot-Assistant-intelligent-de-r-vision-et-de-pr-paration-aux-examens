from django.urls import path

from reviews.api import StatusView

app_name = "reviews_api"

urlpatterns = [
    path("<uuid:ai_request_id>/status/", StatusView.as_view(), name="status"),
]
