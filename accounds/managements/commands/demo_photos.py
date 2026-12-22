"""
Демо пайдаланушыларға аватар мен баннер қояды:
  python manage.py demo_photos          # суреті жоқтарға ғана
  python manage.py demo_photos --force  # барлығын қайта қою

Суреттер жобаның ішінде (accounts/demo_photos/), интернет керек емес.
Файл болмаса ғана i.pravatar.cc / picsum.photos-тан жүктеледі.
"""
import urllib.request
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

User = get_user_model()
BUNDLED = Path(__file__).resolve().parents[2] / "demo_photos"

AVATAR_URL = "https://i.pravatar.cc/600?img={path}"
BANNER_URL = "https://picsum.photos/seed/{seed}/1400/420"

# username → (портрет, баннер seed)
DEMO_PHOTOS = {
    "aruzhan": ("45", "linguachat-astana"),
    "john": ("8", "linguachat-london"),
    "anna": ("32", "linguachat-berlin"),
    "carlos": ("60", "linguachat-madrid"),
    "minji": ("25", "linguachat-seoul"),
    "yuki": ("35", "linguachat-tokyo"),
    "dana": ("44", "linguachat-almaty"),
    "liam": ("13", "linguachat-toronto"),
    "aigerim": ("42", "linguachat-steppe"),
    "mehmet": ("59", "linguachat-istanbul"),
    "sofia": ("36", "linguachat-rome"),
    "lucas": ("12", "linguachat-paris"),
}


def load(filename, url):
    local = BUNDLED / filename
    return local.read_bytes() if local.exists() else download(url)


def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (LinguaChat demo)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


class Command(BaseCommand):
    help = "Демо пайдаланушыларға фото және баннер қояды"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Бар суреттерді де ауыстыру")

    def handle(self, *args, **options):
        force = options["force"]
        done = failed = 0
        for username, (portrait, seed) in DEMO_PHOTOS.items():
            user = User.objects.filter(username=username).select_related("profile").first()
            if not user:
                continue
            profile = user.profile
            changed = []
            try:
                if force or not (profile.avatar and profile.avatar.storage.exists(profile.avatar.name)):
                    profile.avatar.save(f"{username}.jpg", ContentFile(load(f"{username}.jpg", AVATAR_URL.format(path=portrait))), save=False)
                    changed.append("avatar")
                if force or not (profile.banner and profile.banner.storage.exists(profile.banner.name)):
                    profile.banner.save(f"{username}-banner.jpg", ContentFile(load(f"{username}-banner.jpg", BANNER_URL.format(seed=seed))), save=False)
                    changed.append("banner")
            except OSError as exc:
                failed += 1
                self.stdout.write(self.style.WARNING(f"{username}: суретті жүктеу мүмкін болмады ({exc})"))
            if changed:
                profile.save(update_fields=changed)
                done += 1
        if done or failed:
            self.stdout.write(self.style.SUCCESS(f"Суреттер жаңартылды: {done}, қате: {failed}"))
        else:
            self.stdout.write("Демо суреттер бұрыннан бар.")
