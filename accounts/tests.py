from django.contrib.auth import authenticate, get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import UserLanguageForm
from .friends import relation
from .models import FriendRequest, Language, UserLanguage
from .utils import interests_set, language_sets, match_info

User = get_user_model()


def make_user(username, native=None, **extra):
    user = User.objects.create_user(
        username, f"{username}@mail.kz", "secret-pass-123", **extra)
    if native:
        user.profile.native_language = native
        user.profile.save()
    return user


class RegisterTests(TestCase):
    def post(self, **fields):
        data = {"username": "aruzhan99", "email": "a@mail.kz",
                "password1": "Qwerty-2026", "password2": "Qwerty-2026"}
        data.update(fields)
        return self.client.post(reverse("accounts:register"), data)

    def test_valid_registration_creates_profile_and_logs_in(self):
        response = self.post(full_name="Аружан")
        self.assertRedirects(response, reverse("accounts:profile_edit"))
        user = User.objects.get(username="aruzhan99")
        self.assertTrue(hasattr(user, "profile"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_cyrillic_username_rejected(self):
        response = self.post(username="аружан")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_duplicate_email_rejected_case_insensitive(self):
        User.objects.create_user("first", "a@mail.kz", "x-pass-123")
        self.post(email="A@MAIL.KZ")
        self.assertEqual(User.objects.count(), 1)

    def test_login_by_email(self):
        make_user("dana")
        self.assertIsNotNone(authenticate(
            username="DANA@mail.kz", password="secret-pass-123"))
        self.assertIsNone(authenticate(
            username="dana@mail.kz", password="wrong"))


class LanguageFormTests(TestCase):
    def setUp(self):
        self.kk = Language.objects.create(name="Қазақ тілі", code="kk")
        self.en = Language.objects.create(name="Ағылшын тілі", code="en")
        self.user = make_user("aigerim", native=self.kk)

    def test_fluent_language_has_no_level(self):
        form = UserLanguageForm(
            {"language": self.en.pk, "kind": "speaks", "level": "B2"}, user=self.user)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["level"], "")

    def test_learning_language_requires_level(self):
        form = UserLanguageForm(
            {"language": self.en.pk, "kind": "learning", "level": ""}, user=self.user)
        self.assertIn("level", form.errors)

    def test_native_language_cannot_be_added(self):
        form = UserLanguageForm(
            {"language": self.kk.pk, "kind": "learning", "level": "A1"}, user=self.user)
        self.assertIn("language", form.errors)


class MatchTests(TestCase):
    def test_mutual_learners_are_perfect_match(self):
        kk = Language.objects.create(name="Қазақ тілі", code="kk")
        en = Language.objects.create(name="Ағылшын тілі", code="en")
        me = make_user("me", native=kk)
        other = make_user("john", native=en)
        UserLanguage.objects.create(
            user=me, language=en, kind="learning", level="B1")
        UserLanguage.objects.create(
            user=other, language=kk, kind="learning", level="A1")
        me.profile.interests = "музыка, кино"
        me.profile.save()
        other.profile.interests = "Кино, спорт"
        other.profile.save()

        info = match_info(language_sets(me), interests_set(
            me), other, Language.objects.in_bulk())
        self.assertTrue(info["perfect"])
        self.assertEqual(info["common_interests"], ["кино"])
        # 3 (ол маған көмектеседі) + 3 (мен оған) + 1 (ортақ қызығушылық) + 3 (өзара) = 10
        self.assertEqual(info["score"], 10)


class FriendTests(TestCase):
    def test_request_then_accept(self):
        a, b = make_user("alua"), make_user("bekzat")
        self.client.force_login(a)
        self.client.post(reverse("accounts:friend_send", args=["bekzat"]))
        self.assertEqual(relation(a, b)[0], "outgoing")

        self.client.force_login(b)
        self.client.post(reverse("accounts:friend_send", args=["alua"]))
        self.assertEqual(relation(a, b)[0], "friends")
        self.assertEqual(FriendRequest.objects.count(), 1)

    def test_partner_search_hides_self_and_admin(self):
        me = make_user("me")
        make_user("visible")
        make_user("boss", is_superuser=True, is_staff=True)
        self.client.force_login(me)
        response = self.client.get(reverse("accounts:partners"))
        names = {u.username for u in response.context["page"].object_list}
        self.assertEqual(names, {"visible"})
