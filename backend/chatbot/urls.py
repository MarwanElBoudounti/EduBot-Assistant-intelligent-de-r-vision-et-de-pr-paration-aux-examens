from django.urls import path

from chatbot import views

app_name = "chatbot"

urlpatterns = [
    path("", views.home, name="home"),
    path("new/", views.create, name="create"),
    path("history/", views.history, name="history"),
    path("<uuid:conversation_id>/", views.detail, name="detail"),
    path("<uuid:conversation_id>/rename/", views.rename, name="rename"),
    path("<uuid:conversation_id>/delete/", views.delete, name="delete"),
    path("<uuid:conversation_id>/export/", views.export, name="export"),
]
