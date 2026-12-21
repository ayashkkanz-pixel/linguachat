from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from . import ai
from .models import SavedWord, WordLookup

User = get_user_model()


class WordTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alua", "alua@mail.kz", "secret-pass-123")
        self.client.force_login(self.user)

    def test_add_word(self):
        self.client.post(reverse("learning:word_add"), {"word": "travel", "translation": "саяхат"})
        word = SavedWord.objects.get()
        self.assertEqual((word.user, word.word, word.translation), (self.user, "travel", "саяхат"))

    def test_word_without_translation_is_rejected(self):
        self.client.post(reverse("learning:word_add"), {"word": "travel"})
        self.assertFalse(SavedWord.objects.exists())

    def test_other_user_cannot_touch_word(self):
        word = SavedWord.objects.create(user=self.user, word="book", translation="кітап")
        other = User.objects.create_user("other", "o@mail.kz", "secret-pass-123")
        self.client.force_login(other)
        self.assertEqual(self.client.post(reverse("learning:word_delete", args=[word.pk])).status_code, 404)
        self.assertTrue(SavedWord.objects.filter(pk=word.pk).exists())

    def test_review_known_marks_word_learned(self):
        word = SavedWord.objects.create(user=self.user, word="book", translation="кітап")
        data = self.client.post(reverse("learning:word_review", args=[word.pk]), {"result": "known"}).json()
        self.assertEqual((data["is_learned"], data["review_count"]), (True, 1))


class AiLookupTests(TestCase):
    url = reverse("learning:ai_lookup")

    def setUp(self):
        cache.clear()  # лимит есептегіші кэште сақталады
        self.user = User.objects.create_user("alua", "alua@mail.kz", "secret-pass-123")
        self.client.force_login(self.user)

    def lookup(self, text, **extra):
        return self.client.post(self.url, {"text": text, "source": "en", "target": "kk", **extra}, content_type="application/json")

    def test_empty_text(self):
        self.assertEqual(self.lookup("  ").status_code, 400)

    def test_cached_result_needs_no_network(self):
        WordLookup.objects.create(text="travel", source="en", target="kk", data={"translation": "саяхат"})
        with mock.patch.object(ai, "translate", side_effect=AssertionError("network called")):
            data = self.lookup("Travel").json()
        self.assertTrue(data["data"]["cached"])
        self.assertEqual(WordLookup.objects.get().hits, 2)

    def test_all_services_down(self):
        with mock.patch.object(ai, "translate", side_effect=OSError), mock.patch.object(ai, "active_provider", return_value=None):
            response = self.lookup("travel")
        self.assertEqual(response.status_code, 502)

    @override_settings(AI_REQUESTS_PER_MINUTE=2)
    def test_rate_limit(self):
        with mock.patch.object(ai, "lookup", return_value={"translation": "x"}):
            codes = [self.lookup("travel").status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])


class PagesTests(TestCase):
    def test_home_in_three_languages(self):
        for lang, title in (("kk", "Тілді тірі адамдармен үйрен"), ("ru", "Учи язык с живыми людьми"), ("en", "Learn languages with real people")):
            self.client.cookies["django_language"] = lang
            self.assertContains(self.client.get("/"), title)
