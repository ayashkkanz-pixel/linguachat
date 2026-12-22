from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import FriendRequest, Language, Profile, UserLanguage

User = get_user_model()


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ("flag", "name", "name_en", "code", "speakers_count")
    search_fields = ("name", "name_en", "code")

    @admin.display(description=_("Ана тілі ретінде"))
    def speakers_count(self, obj):
        return obj.native_speakers.count()


class UserLanguageInline(admin.TabularInline):
    model = UserLanguage
    extra = 0


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0


admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [ProfileInline, UserLanguageInline]
    list_display = ("username", "email", "native_language",
                    "is_active", "is_staff", "date_joined")
    list_filter = ("is_active", "is_staff", "profile__native_language")

    @admin.display(description=_("Ана тілі"))
    def native_language(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.native_language if profile else "—"


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "native_language",
                    "learning_goal", "country", "is_open_to_chat", "created_at")
    list_filter = ("native_language", "is_open_to_chat")
    search_fields = ("user__username", "full_name", "interests", "country")


@admin.register(UserLanguage)
class UserLanguageAdmin(admin.ModelAdmin):
    list_display = ("user", "language", "kind", "level")
    list_filter = ("language", "kind", "level")
    search_fields = ("user__username",)


@admin.register(FriendRequest)
class FriendRequestAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "status",
                    "created_at", "responded_at")
    list_filter = ("status",)
    search_fields = ("from_user__username", "to_user__username")
