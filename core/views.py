from django.contrib.auth import get_user_model
from django.db.models import Count
from django.shortcuts import render

from accounts.models import Language
from chat.models import Message

User = get_user_model()


def home(request):
    """Басты бет: платформа туралы ақпарат, статистика және тілдер тізімі."""
    people = list(
        User.objects.filter(is_active=True, is_superuser=False, profile__is_open_to_chat=True)
        .exclude(profile__avatar="")
        .select_related("profile__native_language")
        .prefetch_related("user_languages__language")
        .order_by("-date_joined")[:6]
    )
    for u in people:
        # Карточкада үйреніп жүрген тілдердің ең жоғары деңгейдегісін көрсетеміз
        langs = list(u.user_languages.all())
        u.top_lang = max((ul for ul in langs if ul.is_learning), key=lambda ul: ul.level, default=None)
        u.learning = [ul.language for ul in langs if ul.is_learning]

    context = {
        "stats": {
            "users": User.objects.filter(is_active=True, is_superuser=False).count(),
            "languages": Language.objects.count(),
            "messages": Message.objects.count(),
        },
        # Танымал тілдер бірінші тұрады
        "languages": Language.objects.annotate(n=Count("user_languages")).order_by("-n", "name"),
        "people": people,
    }
    return render(request, "core/home.html", context)
