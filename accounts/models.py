from datetime import date

from django.conf import settings
from django.db import models
from django.utils.translation import gettext, gettext_lazy as _

LEVEL_CHOICES = [
    ("A1", _("A1 (бастауыш)")),
    ("A2", _("A2 (қарапайым)")),
    ("B1", _("B1 (орта)")),
    ("B2", _("B2 (ортадан жоғары)")),
    ("C1", _("C1 (жоғары)")),
    ("C2", _("C2 (еркін)")),
]

GENDER_CHOICES = [("female", _("Әйел")), ("male", _("Ер"))]

LEARNING_GOAL_CHOICES = [
    ("travel", _("Саяхат")),
    ("career", _("Мансап / жұмыс")),
    ("study", _("Шетелде оқу")),
    ("exam", _("Емтихан (IELTS, TOEFL, ...)")),
    ("friends", _("Жаңа достар табу")),
    ("culture", _("Мәдениетке қызығушылық")),
    ("other", _("Басқа")),
]

CHAT_STYLE_CHOICES = [
    ("any", _("Кез келген")),
    ("text", _("Мәтінмен жазысу")),
    ("voice", _("Дауыстық хабарлама")),
    ("video", _("Бейне қоңырау")),
]

BANNER_PRESETS = [
    ("violet", _("Күлгін")),
    ("ocean", _("Мұхит")),
    ("sunset", _("Күн батуы")),
    ("forest", _("Орман")),
    ("night", _("Түнгі аспан")),
    ("peach", _("Шабдалы")),
]


class Language(models.Model):
    """Платформадағы тілдер тізімі (әкімші басқарады)."""

    name = models.CharField(_("Атауы"), max_length=60, unique=True)
    name_en = models.CharField(_("Ағылшынша атауы"), max_length=60, blank=True)
    code = models.CharField(_("Коды (ISO)"), max_length=10, unique=True)
    flag = models.CharField(_("Ту (emoji)"), max_length=8, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("Тіл")
        verbose_name_plural = _("Тілдер")

    def __str__(self):
        return self.label

    @property
    def label(self):
        """Тіл атауы ағымдағы интерфейс тілінде: «Ағылшын тілі» / «Английский» / «English»."""
        return gettext(self.name)

    @property
    def short(self):
        """Қысқа атау: «ағылшын» / «английский» / «English»."""
        return gettext(self.name.removesuffix(" тілі").lower())

    @property
    def flag_code(self):
        """🇬🇧 → "gb": Windows emoji-туларды көрсетпейді, сондықтан суретін flagcdn-нан аламыз."""
        return "".join(chr(ord(c) - 0x1F1E6 + 97) for c in self.flag if 0x1F1E6 <= ord(c) <= 0x1F1FF)


class Profile(models.Model):
    """Пайдаланушының жеке профилі."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile", verbose_name=_("Пайдаланушы")
    )
    full_name = models.CharField(_("Аты-жөні"), max_length=120, blank=True)
    avatar = models.ImageField(_("Фото"), upload_to="avatars/", blank=True)
    banner = models.ImageField(_("Баннер суреті"), upload_to="banners/", blank=True)
    banner_preset = models.CharField(_("Баннер түсі"), max_length=20, choices=BANNER_PRESETS, default="violet")
    country = models.CharField(_("Ел / қала"), max_length=80, blank=True)
    birth_date = models.DateField(_("Туған күні"), null=True, blank=True)
    gender = models.CharField(_("Жынысы"), max_length=10, choices=GENDER_CHOICES, blank=True)
    occupation = models.CharField(_("Оқу орны / жұмысы"), max_length=120, blank=True)
    native_language = models.ForeignKey(
        Language,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="native_speakers",
        verbose_name=_("Ана тілі"),
    )
    learning_goal = models.CharField(_("Тіл үйрену мақсаты"), max_length=20, choices=LEARNING_GOAL_CHOICES, blank=True)
    bio = models.TextField(_("Өзім туралы"), max_length=600, blank=True)
    interests = models.CharField(
        _("Қызығушылықтар"), max_length=255, blank=True, help_text=_("Үтір арқылы жазыңыз: саяхат, музыка, кітап")
    )
    favorite_topics = models.CharField(
        _("Сөйлесуге ұнайтын тақырыптар"), max_length=255, blank=True, help_text=_("Мысалы: кино, технология, тамақ")
    )
    availability = models.CharField(
        _("Сөйлесуге ыңғайлы уақыт"), max_length=120, blank=True, help_text=_("Мысалы: кешкі 19:00–22:00, демалыс күндері")
    )
    chat_style = models.CharField(_("Сөйлесу форматы"), max_length=10, choices=CHAT_STYLE_CHOICES, default="any")
    telegram = models.CharField("Telegram", max_length=64, blank=True, help_text="@username")
    instagram = models.CharField("Instagram", max_length=64, blank=True, help_text="@username")
    is_open_to_chat = models.BooleanField(_("Жаңа серіктестермен сөйлесуге дайынмын"), default=True)
    created_at = models.DateTimeField(_("Құрылған уақыты"), auto_now_add=True)

    class Meta:
        verbose_name = _("Профиль")
        verbose_name_plural = _("Профильдер")

    def __str__(self):
        return f"{self.display_name} профилі"

    @property
    def display_name(self):
        return self.full_name or self.user.username

    @property
    def initial(self):
        return (self.display_name[:1] or "?").upper()

    @property
    def avatar_hue(self):
        """Фотосы жоқ қолданушылардың аватар түсін анықтайды."""
        return (self.user_id * 47) % 360

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = date.today()
        born = self.birth_date
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    def interests_list(self):
        return [item.strip() for item in self.interests.split(",") if item.strip()]

    def topics_list(self):
        return [item.strip() for item in self.favorite_topics.split(",") if item.strip()]

    @property
    def telegram_handle(self):
        return self.telegram.strip().lstrip("@")

    @property
    def instagram_handle(self):
        return self.instagram.strip().lstrip("@")

    @property
    def is_complete(self):
        return bool(self.native_language_id) and self.user.user_languages.exists()


class UserLanguage(models.Model):
    """Пайдаланушы қандай тілді біледі / үйреніп жүр және деңгейі."""

    KIND_LEARNING = "learning"
    KIND_SPEAKS = "speaks"
    KIND_CHOICES = [
        (KIND_LEARNING, _("Үйреніп жүрмін")),
        (KIND_SPEAKS, _("Еркін сөйлеймін")),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_languages", verbose_name=_("Пайдаланушы")
    )
    language = models.ForeignKey(
        Language, on_delete=models.CASCADE, related_name="user_languages", verbose_name=_("Тіл")
    )
    kind = models.CharField(_("Түрі"), max_length=10, choices=KIND_CHOICES, default=KIND_LEARNING)
    # еркін сөйлейтін тілге деңгей қойылмайды, сондықтан бос болуы мүмкін
    level = models.CharField(_("Деңгейі"), max_length=2, choices=LEVEL_CHOICES, default="A1", blank=True)

    class Meta:
        unique_together = ("user", "language")
        ordering = ["kind", "language__name"]
        verbose_name = _("Пайдаланушы тілі")
        verbose_name_plural = _("Пайдаланушылар тілдері")

    def __str__(self):
        return f"{self.user.username}: {self.language.name} ({self.level or '-'}, {self.get_kind_display()})"

    @property
    def is_learning(self):
        return self.kind == self.KIND_LEARNING


class FriendRequest(models.Model):
    """Достық сұранысы. Қабылданған сұраныс = достық байланыс."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    STATUS_CHOICES = [(PENDING, _("Күтуде")), (ACCEPTED, _("Қабылданды")), (DECLINED, _("Бас тартылды"))]

    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_friend_requests", verbose_name=_("Кімнен")
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_friend_requests", verbose_name=_("Кімге")
    )
    status = models.CharField(_("Күйі"), max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(_("Жіберілген уақыты"), auto_now_add=True)
    responded_at = models.DateTimeField(_("Жауап берілген уақыты"), null=True, blank=True)

    class Meta:
        unique_together = ("from_user", "to_user")
        ordering = ["-created_at"]
        verbose_name = _("Достық сұранысы")
        verbose_name_plural = _("Достық сұраныстары")

    def __str__(self):
        return f"{self.from_user.username} → {self.to_user.username} ({self.get_status_display()})"
