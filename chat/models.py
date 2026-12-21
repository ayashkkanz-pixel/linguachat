from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Conversation(models.Model):
    """Чат бөлмесі (екі пайдаланушы арасындағы жеке сөйлесу)."""

    created_at = models.DateTimeField(_("Құрылған уақыты"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Соңғы белсенділік"), default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = _("Чат бөлмесі")
        verbose_name_plural = _("Чат бөлмелері")

    def __str__(self):
        names = ", ".join(m.user.username for m in self.members.select_related("user"))
        return f"Чат #{self.pk} ({names})"

    def other_member(self, user):
        for member in self.members.all():
            if member.user_id != user.id:
                return member.user
        return user

    @classmethod
    def get_or_create_direct(cls, user1, user2):
        """Екі адам арасындағы чат бар болса — соны, жоқ болса — жаңасын қайтарады."""
        candidates = cls.objects.filter(members__user=user1).filter(members__user=user2).distinct()
        for conversation in candidates:
            if conversation.members.count() == 2:
                return conversation
        with transaction.atomic():
            conversation = cls.objects.create()
            ConversationMember.objects.create(conversation=conversation, user=user1)
            ConversationMember.objects.create(conversation=conversation, user=user2)
        return conversation


class ConversationMember(models.Model):
    """Чатқа қатысушы."""

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="members", verbose_name=_("Чат")
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_memberships", verbose_name=_("Пайдаланушы")
    )
    joined_at = models.DateTimeField(_("Қосылған уақыты"), auto_now_add=True)
    last_read_at = models.DateTimeField(_("Соңғы оқылған уақыты"), null=True, blank=True)

    class Meta:
        unique_together = ("conversation", "user")
        verbose_name = _("Чат қатысушысы")
        verbose_name_plural = _("Чат қатысушылары")

    def __str__(self):
        return f"{self.user.username} → чат #{self.conversation_id}"


class Message(models.Model):
    """Чаттағы хабарлама."""

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages", verbose_name=_("Чат")
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_messages", verbose_name=_("Авторы")
    )
    text = models.TextField(_("Мәтін"), max_length=2000, blank=True)
    audio = models.FileField(_("Дауыстық хабарлама"), upload_to="voice/%Y/%m/", blank=True)
    duration = models.PositiveSmallIntegerField(_("Ұзақтығы (сек)"), default=0)
    created_at = models.DateTimeField(_("Жіберілген уақыты"), default=timezone.now, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = _("Хабарлама")
        verbose_name_plural = _("Хабарламалар")

    def __str__(self):
        return f"{self.author.username}: {self.text[:40]}"

    @property
    def duration_label(self):
        return f"{self.duration // 60}:{self.duration % 60:02d}"

    def to_dict(self):
        local = timezone.localtime(self.created_at)
        return {
            "id": self.id,
            "author_id": self.author_id,
            "author": self.author.username,
            "author_name": self.author.profile.display_name,
            "text": self.text,
            "audio": self.audio.url if self.audio else "",
            "duration": self.duration_label,
            "time": local.strftime("%H:%M"),
            "day": local.strftime("%Y-%m-%d"),
            "date": local.strftime("%d.%m.%Y"),
            "created_at": local.isoformat(),
        }
