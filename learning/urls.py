from django.urls import path

from . import views

app_name = "learning"

urlpatterns = [
    path("", views.word_list, name="words"),
    path("add/", views.word_add, name="word_add"),
    path("practice/", views.practice, name="practice"),
    path("translator/", views.translator, name="translator"),
    path("ai/lookup/", views.ai_lookup, name="ai_lookup"),
    path("<int:pk>/edit/", views.word_edit, name="word_edit"),
    path("<int:pk>/toggle/", views.word_toggle, name="word_toggle"),
    path("<int:pk>/delete/", views.word_delete, name="word_delete"),
    path("<int:pk>/review/", views.word_review, name="word_review"),
]
