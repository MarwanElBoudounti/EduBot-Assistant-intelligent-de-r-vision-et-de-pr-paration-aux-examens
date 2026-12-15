from django.urls import path

from chatbot.api import MessageCreateView

app_name = "chatbot_api"

urlpatterns = [
    path("conversations/<uuid:conversation_id>/messages/", MessageCreateView.as_view(), name="send"),
]
