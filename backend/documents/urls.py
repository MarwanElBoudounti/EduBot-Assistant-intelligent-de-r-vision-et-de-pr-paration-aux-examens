from django.urls import path

from documents import views

app_name = "documents"

urlpatterns = [
    path("", views.library, name="library"),
    path("upload/", views.upload, name="upload"),
    path("assignments/", views.assignments, name="assignments"),
    path("assignments/<int:assignment_id>/delete/", views.remove_assignment, name="remove_assignment"),
    path("<int:document_id>/", views.detail, name="detail"),
    path("<int:document_id>/file/", views.file_view, name="file"),
]
