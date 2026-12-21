from django.contrib import admin

from .models import SavedWord, WordLookup


@admin.register(SavedWord)
class SavedWordAdmin(admin.ModelAdmin):
    list_display = ("word", "translation", "language", "user", "is_learned", "review_count", "created_at")
    list_filter = ("language", "is_learned")
    search_fields = ("word", "translation", "user__username")


@admin.register(WordLookup)
class WordLookupAdmin(admin.ModelAdmin):
    list_display = ("text", "source", "target", "hits", "created_at")
    search_fields = ("text",)
    list_filter = ("source", "target")
