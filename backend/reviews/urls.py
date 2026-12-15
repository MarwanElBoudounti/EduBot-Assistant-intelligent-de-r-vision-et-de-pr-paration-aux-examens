from django.urls import path

from reviews import views

app_name = "reviews"

urlpatterns = [
    path("", views.review_list, name="list"),
    path("<uuid:ai_request_id>/", views.review_detail, name="detail"),
    path("<uuid:ai_request_id>/refresh/", views.review_refresh, name="refresh"),
]
