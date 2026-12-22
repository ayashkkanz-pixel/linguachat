from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameBackend(ModelBackend):
    """Пайдаланушы email немесе пайдаланушы аты арқылы кіре алады."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        if not username or not password:
            return None
        username = username.strip()
        users = UserModel.objects.filter(
            Q(username__iexact=username) | Q(email__iexact=username)).order_by("id")
        user = users.first()
        if user is None:
            # Уақыт бойынша шабуылдан қорғану үшін хэшті бәрібір есептейміз
            UserModel().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
