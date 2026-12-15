from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from accounts.models import Language


class SavedWord(models.Model):
    """Пайдаланушының жеке сөздігіндегі сөз."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_words", verbose_name=_("Пайдаланушы")
    )
    language = models.ForeignKey(
        Language, on_delete=models.SET_NULL, null=True, blank=True, related_name="saved_words", verbose_name=_("Тіл")
    )
    word = models.CharField(_("Сөз"), max_length=120)
    transcription = models.CharField(
        _("Транскрипция"), max_length=120, blank=True)
    part_of_speech = models.CharField(_("Сөз табы"), max_length=60, blank=True)
    translation = models.CharField(_("Аудармасы"), max_length=200)
    meaning = models.TextField(
        _("Мағынасы (түсіндірме)"), max_length=800, blank=True)
    example = models.CharField(_("Мысал сөйлем"), max_length=300, blank=True)
    examples = models.JSONField(_("AI мысалдары"), default=list, blank=True)
    is_learned = models.BooleanField(_("Үйреніп болдым"), default=False)
    review_count = models.PositiveIntegerField(_("Қайталау саны"), default=0)
    created_at = models.DateTimeField(_("Қосылған уақыты"), auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Сақталған сөз")
        verbose_name_plural = _("Сақталған сөздер")

    def __str__(self):
        return f"{self.word} — {self.translation}"

    def to_dict(self):
        example = self.example
        if not example and self.examples:
            first = self.examples[0]
            example = f"{first.get('text', '')} — {first.get('translation', '')}".strip(
                " —")
        return {
            "id": self.id,
            "word": self.word,
            "translation": self.translation,
            "transcription": self.transcription,
            "example": example,
            "language": str(self.language) if self.language else "",
            "lang_code": self.language.code if self.language else "",
        }


class WordLookup(models.Model):
    """AI / Google Translate нәтижелерінің кэші (API-ге қайта-қайта сұраныс жібермеу үшін)."""

    text = models.CharField(_("Мәтін"), max_length=200)
    source = models.CharField(_("Бастапқы тіл"), max_length=10)
    target = models.CharField(_("Аударма тілі"), max_length=10)
    data = models.JSONField(_("Нәтиже"), default=dict)
    hits = models.PositiveIntegerField(_("Қолданылу саны"), default=1)
    created_at = models.DateTimeField(_("Құрылған уақыты"), auto_now_add=True)

    class Meta:
        unique_together = ("text", "source", "target")
        verbose_name = _("AI іздеу (кэш)")
        verbose_name_plural = _("AI іздеулері (кэш)")

    def __str__(self):
        return f"{self.text} ({self.source}→{self.target})"
