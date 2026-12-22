from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.LinguaLoginView.as_view(), name="login"),
    path("logout/", views.LinguaLogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
    path("profile/avatar/", views.avatar_update, name="avatar_update"),
    path("profile/banner/", views.banner_update, name="banner_update"),
    path("profile/languages/add/", views.language_add, name="language_add"),
    path("profile/languages/<int:pk>/delete/",
         views.language_delete, name="language_delete"),
    path("partners/", views.find_partners, name="partners"),
    path("friends/", views.friends_page, name="friends"),
    path("friends/add/<str:username>/", views.friend_send, name="friend_send"),
    path("friends/remove/<str:username>/",
         views.friend_remove, name="friend_remove"),
    path("friends/request/<int:pk>/cancel/",
         views.friend_cancel, name="friend_cancel"),
    path("friends/request/<int:pk>/accept/", views.friend_respond,
         {"action": "accept"}, name="friend_accept"),
    path("friends/request/<int:pk>/decline/", views.friend_respond,
         {"action": "decline"}, name="friend_decline"),
    path("users/<str:username>/", views.user_detail, name="user_detail"),
]
