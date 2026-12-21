from django.urls import path

from . import views

app_name = "chat"

urlpatterns = [
    path("", views.inbox, name="inbox"),
    path("<int:pk>/", views.conversation_detail, name="conversation"),
    path("<int:pk>/messages/", views.messages_json, name="messages_json"),
    path("<int:pk>/voice/", views.send_voice, name="send_voice"),
    path("<int:pk>/read/", views.mark_read, name="mark_read"),
    path("start/<str:username>/", views.start_conversation, name="start"),
]
