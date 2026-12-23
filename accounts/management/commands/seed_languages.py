from django.core.management.base import BaseCommand

from accounts.models import Language

LANGUAGES = [
    ("kk", "Қазақ тілі", "Kazakh", "🇰🇿"),
    ("ru", "Орыс тілі", "Russian", "🇷🇺"),
    ("en", "Ағылшын тілі", "English", "🇬🇧"),
    ("de", "Неміс тілі", "German", "🇩🇪"),
    ("fr", "Француз тілі", "French", "🇫🇷"),
    ("es", "Испан тілі", "Spanish", "🇪🇸"),
    ("it", "Итальян тілі", "Italian", "🇮🇹"),
    ("pt", "Португал тілі", "Portuguese", "🇵🇹"),
    ("zh", "Қытай тілі", "Chinese", "🇨🇳"),
    ("ko", "Корей тілі", "Korean", "🇰🇷"),
    ("ja", "Жапон тілі", "Japanese", "🇯🇵"),
    ("tr", "Түрік тілі", "Turkish", "🇹🇷"),
    ("ar", "Араб тілі", "Arabic", "🇸🇦"),
    ("uz", "Өзбек тілі", "Uzbek", "🇺🇿"),
]


class Command(BaseCommand):
    help = "Тілдер тізімін дерекқорға жүктейді"

    def handle(self, *args, **options):
        created = 0
        for code, name, name_en, flag in LANGUAGES:
            _, is_new = Language.objects.update_or_create(
                code=code, defaults={"name": name, "name_en": name_en, "flag": flag}
            )
            created += int(is_new)
        self.stdout.write(self.style.SUCCESS(f"Тілдер дайын: {len(LANGUAGES)} (жаңа: {created})"))
