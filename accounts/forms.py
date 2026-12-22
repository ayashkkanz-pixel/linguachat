import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .models import LEVEL_CHOICES, Language, Profile, UserLanguage

User = get_user_model()

# Логин: латын әрпінен басталады, әрі қарай a-z, 0-9 және _ (барлығы 3-30 таңба)
USERNAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,29}")


class RegisterForm(StyledFormMixin, UserCreationForm):
    full_name = forms.CharField(
        label=_("Аты-жөні"), max_length=120, required=False)
    email = forms.EmailField(label=_("Электрондық пошта"))

    field_order = ["full_name", "username", "email", "password1", "password2"]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Логин")
        self.fields["username"].help_text = _(
            "Тек латын әріптері (a-z), сандар және _ белгісі. Мысалы: aruzhan99")
        self.fields["username"].widget.attrs.update(
            {"placeholder": "aruzhan99", "pattern": USERNAME_RE.pattern,
                "autocapitalize": "none", "spellcheck": "false"}
        )
        self.fields["password1"].label = _("Құпиясөз")
        self.fields["password1"].help_text = _(
            "Кемінде 8 таңба, тек сандардан тұрмауы керек.")
        self.fields["password2"].label = _("Құпиясөзді қайталаңыз")
        self.fields["password2"].help_text = ""
        self.fields["full_name"].widget.attrs["placeholder"] = _(
            "Мысалы: Аружан Серікова")
        self.fields["email"].widget.attrs["placeholder"] = "example@mail.com"

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if not USERNAME_RE.fullmatch(username):
            raise forms.ValidationError(
                _("Логин латын әрпінен басталып, тек латын әріптері, сандар және _ белгісінен тұруы керек (3-30 таңба).")
            )
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("Бұл email бойынша аккаунт бар."))
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile, _created = Profile.objects.get_or_create(user=user)
            profile.full_name = self.cleaned_data.get("full_name", "")
            profile.save()
        return user


class LoginForm(StyledFormMixin, AuthenticationForm):
    error_messages = {
        "invalid_login": _("Email/логин немесе құпиясөз қате."),
        "inactive": _("Бұл аккаунт бұғатталған."),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Email немесе логин")
        self.fields["username"].widget.attrs["placeholder"] = "example@mail.com"
        self.fields["password"].label = _("Құпиясөз")


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = (
            "full_name", "avatar", "country", "birth_date", "gender", "occupation", "native_language",
            "learning_goal", "chat_style", "availability", "bio", "interests", "favorite_topics",
            "telegram", "instagram", "is_open_to_chat",
        )
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4, "placeholder": _("Өзіңіз туралы қысқаша жазыңыз...")}),
            "avatar": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "birth_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["native_language"].empty_label = _(
            "Ана тіліңізді таңдаңыз")
        self.fields["gender"].choices = [
            ("", _("Көрсетпеу"))] + list(self.fields["gender"].choices)[1:]
        self.fields["learning_goal"].choices = [("", _("Мақсатыңызды таңдаңыз"))] + list(
            self.fields["learning_goal"].choices
        )[1:]
        self.fields["interests"].widget.attrs["placeholder"] = _(
            "саяхат, кітап оқу, музыка")
        self.fields["favorite_topics"].widget.attrs["placeholder"] = _(
            "кино, технология, тамақ")
        self.fields["country"].widget.attrs["placeholder"] = _(
            "Қазақстан, Астана")
        self.fields["occupation"].widget.attrs["placeholder"] = _(
            "Студент, Astana Polytechnic")
        self.fields["availability"].widget.attrs["placeholder"] = _(
            "Кешкі 19:00–22:00")
        self.fields["telegram"].widget.attrs["placeholder"] = "@username"
        self.fields["instagram"].widget.attrs["placeholder"] = "@username"


class AvatarForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("avatar",)


class BannerForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("banner",)


class UserLanguageForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = UserLanguage
        fields = ("language", "kind", "level")

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["language"].empty_label = _("Тілді таңдаңыз")

    def clean_language(self):
        language = self.cleaned_data["language"]
        if self.user is not None:
            if UserLanguage.objects.filter(user=self.user, language=language).exists():
                raise forms.ValidationError(_("Бұл тіл тізіміңізде бар."))
            if self.user.profile.native_language_id == language.id:
                raise forms.ValidationError(_("Бұл тіл сіздің ана тіліңіз."))
        return language

    def clean(self):
        data = super().clean()
        if data.get("kind") == UserLanguage.KIND_SPEAKS:
            data["level"] = ""  # A1–C2 тек үйреніп жүрген тілге қатысты
        elif not data.get("level"):
            self.add_error("level", _("Деңгейді таңдаңыз."))
        return data


class PartnerSearchForm(StyledFormMixin, forms.Form):
    ROLE_ANY = "any"
    ROLE_NATIVE = "native"
    ROLE_LEARNING = "learning"
    ROLE_CHOICES = [
        (ROLE_NATIVE, _("Бұл тілде сөйлейтіндер")),
        (ROLE_LEARNING, _("Бұл тілді үйреніп жүргендер")),
        (ROLE_ANY, _("Барлығы")),
    ]

    q = forms.CharField(label=_("Іздеу"), required=False)
    language = forms.ModelChoiceField(
        label=_("Тіл"), queryset=Language.objects.all(), required=False, empty_label=_("Барлық тілдер")
    )
    role = forms.ChoiceField(label=_("Кімді іздейсіз"),
                             choices=ROLE_CHOICES, required=False)
    level = forms.ChoiceField(label=_("Деңгей"), choices=[(
        "", _("Кез келген деңгей"))] + LEVEL_CHOICES, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["q"].widget.attrs["placeholder"] = _("Аты, қызығушылық...")
