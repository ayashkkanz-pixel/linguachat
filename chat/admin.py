from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Conversation, ConversationMember, Message


class MemberInline(admin.TabularInline):
    model = ConversationMember
    extra = 0


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("author", "text", "created_at")
    readonly_fields = ("created_at",)


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "__str__", "created_at", "updated_at")
    inlines = [MemberInline, MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "author", "short_text", "created_at")
    list_filter = ("created_at",)
    search_fields = ("text", "author__username")

    @admin.display(description=_("Мәтін"))
    def short_text(self, obj):
        return obj.text[:60]


@admin.register(ConversationMember)
class ConversationMemberAdmin(admin.ModelAdmin):
    list_display = ("conversation", "user", "joined_at", "last_read_at")
