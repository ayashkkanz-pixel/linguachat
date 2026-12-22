from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from core.utils import safe_next
from learning.models import SavedWord

from .forms import (
    AvatarForm, BannerForm, LoginForm, PartnerSearchForm, ProfileForm, RegisterForm, UserLanguageForm,
)
from .friends import friends_of, relation, relations_map
from .models import FriendRequest, Language, UserLanguage
from .utils import interests_set, language_sets, match_info

User = get_user_model()


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:partners")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="accounts.backends.EmailOrUsernameBackend")
        messages.success(request, _(
            "Тіркелу сәтті өтті! Енді профиліңізді толтырыңыз."))
        return redirect("accounts:profile_edit")
    return render(request, "accounts/register.html", {"form": form})


class LinguaLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class LinguaLogoutView(LogoutView):
    next_page = "core:home"


@login_required
def profile(request):
    return redirect("accounts:user_detail", username=request.user.username)


@login_required
def profile_edit(request):
    profile = request.user.profile
    form = ProfileForm(request.POST or None,
                       request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        # Ана тілі тізімде «үйреніп жүрмін» ретінде тұрса — алып тастаймыз
        if profile.native_language_id:
            UserLanguage.objects.filter(
                user=request.user, language_id=profile.native_language_id).delete()
        messages.success(request, _("Профиль сақталды."))
        return redirect("accounts:profile_edit")

    context = {
        "form": form,
        "language_form": UserLanguageForm(user=request.user),
        "user_languages": request.user.user_languages.select_related("language"),
    }
    return render(request, "accounts/profile_edit.html", context)


@login_required
@require_POST
def avatar_update(request):
    profile = request.user.profile
    if request.POST.get("remove"):
        profile.avatar.delete(save=False)
        profile.avatar = ""
        profile.save(update_fields=["avatar"])
        messages.info(request, _("Аватар өшірілді."))
    else:
        form = AvatarForm(request.POST, request.FILES, instance=profile)
        if form.is_valid() and request.FILES.get("avatar"):
            form.save()
            messages.success(request, _("Аватар жаңартылды."))
        else:
            messages.error(request, _(
                "Сурет файлын таңдаңыз (JPG, PNG, WEBP)."))
    return redirect(safe_next(request, "accounts:profile"))


@login_required
@require_POST
def banner_update(request):
    """Баннерге өз суретін жүктеу."""
    form = BannerForm(request.POST, request.FILES,
                      instance=request.user.profile)
    if request.FILES.get("banner") and form.is_valid():
        form.save()
        messages.success(request, _("Баннер жаңартылды."))
    else:
        messages.error(request, _("Сурет файлын таңдаңыз (JPG, PNG, WEBP)."))
    return redirect(safe_next(request, "accounts:profile"))


@login_required
@require_POST
def language_add(request):
    form = UserLanguageForm(request.POST, user=request.user)
    if form.is_valid():
        item = form.save(commit=False)
        item.user = request.user
        item.save()
        messages.success(request, _("%(name)s қосылды.") %
                         {"name": item.language.label})
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("accounts:profile_edit")


@login_required
@require_POST
def language_delete(request, pk):
    item = get_object_or_404(UserLanguage, pk=pk, user=request.user)
    name = item.language.label
    item.delete()
    messages.info(request, _("%(name)s тізімнен өшірілді.") % {"name": name})
    return redirect("accounts:profile_edit")


@login_required
def user_detail(request, username):
    profile_user = get_object_or_404(
        User.objects.select_related("profile__native_language").prefetch_related(
            "user_languages__language"),
        username=username,
        is_active=True,
    )
    is_self = profile_user == request.user
    langs = list(profile_user.user_languages.all())
    friends = list(friends_of(profile_user))
    rel, rel_req = relation(request.user, profile_user)
    context = {
        "profile_user": profile_user,
        "is_self": is_self,
        "learning": [ul for ul in langs if ul.is_learning],
        "speaks": [ul for ul in langs if not ul.is_learning],
        "word_count": SavedWord.objects.filter(user=profile_user).count(),
        "friends": friends[:9],
        "friends_count": len(friends),
        "rel": rel,
        "rel_req": rel_req,
    }
    if not is_self:
        context["match"] = match_info(
            language_sets(request.user), interests_set(
                request.user), profile_user, Language.objects.in_bulk()
        )
    return render(request, "accounts/user_detail.html", context)


@login_required
def find_partners(request):
    form = PartnerSearchForm(request.GET or None)
    users = (
        User.objects.filter(is_active=True, is_superuser=False,
                            profile__is_open_to_chat=True)
        .exclude(pk=request.user.pk)
        .select_related("profile__native_language")
        .prefetch_related("user_languages__language")
    )

    if form.is_valid():
        data = form.cleaned_data
        language = data.get("language")
        role = data.get("role") or PartnerSearchForm.ROLE_NATIVE
        level = data.get("level")
        query = (data.get("q") or "").strip()

        if language:
            if role == PartnerSearchForm.ROLE_NATIVE:
                users = users.filter(
                    Q(profile__native_language=language)
                    | Q(user_languages__language=language, user_languages__kind=UserLanguage.KIND_SPEAKS)
                )
            elif role == PartnerSearchForm.ROLE_LEARNING:
                users = users.filter(
                    user_languages__language=language, user_languages__kind=UserLanguage.KIND_LEARNING
                )
            else:
                users = users.filter(Q(profile__native_language=language) | Q(
                    user_languages__language=language))
            # деңгей тек үйреніп жүргендерде болады, ана тілінде сөйлейтіндерге қолданбаймыз
            if level and role != PartnerSearchForm.ROLE_NATIVE:
                users = users.filter(
                    user_languages__language=language,
                    user_languages__kind=UserLanguage.KIND_LEARNING,
                    user_languages__level=level,
                )
        if query:
            users = users.filter(
                Q(username__icontains=query)
                | Q(profile__full_name__icontains=query)
                | Q(profile__interests__icontains=query)
                | Q(profile__country__icontains=query)
                | Q(profile__occupation__icontains=query)
            )

    users = list(users.distinct().order_by("-date_joined")[:300])

    # Әр пайдаланушымен сәйкестікті есептеп, ең жақсыларын жоғары шығарамыз
    my_sets = language_sets(request.user)
    my_interests = interests_set(request.user)
    languages = Language.objects.in_bulk()
    rels = relations_map(request.user)
    for other in users:
        other.match = match_info(my_sets, my_interests, other, languages)
        langs = list(other.user_languages.all())
        other.learning_list = [ul for ul in langs if ul.is_learning]
        other.speaks_list = [ul for ul in langs if not ul.is_learning]
        other.rel, other.rel_req = rels.get(other.id, ("none", None))
    users.sort(key=lambda u: u.match["score"], reverse=True)

    page = Paginator(users, 12).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "form": form,
        "page": page,
        "total": len(users),
        "querystring": params.urlencode(),
        "profile_incomplete": not request.user.profile.is_complete,
    }
    return render(request, "accounts/partners.html", context)


@login_required
def friends_page(request):
    incoming = FriendRequest.objects.filter(to_user=request.user, status=FriendRequest.PENDING).select_related(
        "from_user__profile__native_language"
    )
    outgoing = FriendRequest.objects.filter(from_user=request.user, status=FriendRequest.PENDING).select_related(
        "to_user__profile__native_language"
    )
    friends = friends_of(request.user).prefetch_related(
        "user_languages__language").order_by("username")
    tab = request.GET.get("tab") or (
        "requests" if incoming.exists() else "friends")
    context = {"friends": friends, "incoming": incoming,
               "outgoing": outgoing, "tab": tab}
    return render(request, "accounts/friends.html", context)


@login_required
@require_POST
def friend_send(request, username):
    other = get_object_or_404(User, username=username, is_active=True)
    rel, req = relation(request.user, other)
    if rel == "self":
        messages.info(request, _("Өзіңізге сұраныс жібере алмайсыз."))
    elif rel == "incoming":
        req.status = FriendRequest.ACCEPTED
        req.responded_at = timezone.now()
        req.save(update_fields=["status", "responded_at"])
        messages.success(request, _("%(name)s енді сіздің досыңыз!") % {
                         "name": other.profile.display_name})
    elif rel == "none":
        FriendRequest.objects.update_or_create(
            from_user=request.user,
            to_user=other,
            defaults={"status": FriendRequest.PENDING, "responded_at": None},
        )
        messages.success(request, _("%(name)s пайдаланушысына достық сұранысы жіберілді.") % {
                         "name": other.profile.display_name})
    return redirect(safe_next(request, "accounts:friends"))


@login_required
@require_POST
def friend_respond(request, pk, action):
    req = get_object_or_404(FriendRequest, pk=pk,
                            to_user=request.user, status=FriendRequest.PENDING)
    if action == "accept":
        req.status = FriendRequest.ACCEPTED
        messages.success(request, _("%(name)s енді сіздің досыңыз!") % {
                         "name": req.from_user.profile.display_name})
    else:
        req.status = FriendRequest.DECLINED
        messages.info(request, _("Сұраныс қабылданбады."))
    req.responded_at = timezone.now()
    req.save(update_fields=["status", "responded_at"])
    return redirect(safe_next(request, "accounts:friends"))


@login_required
@require_POST
def friend_cancel(request, pk):
    req = get_object_or_404(
        FriendRequest, pk=pk, from_user=request.user, status=FriendRequest.PENDING)
    req.delete()
    messages.info(request, _("Достық сұранысы қайтарылды."))
    return redirect(safe_next(request, "accounts:friends"))


@login_required
@require_POST
def friend_remove(request, username):
    other = get_object_or_404(User, username=username)
    FriendRequest.objects.filter(
        Q(from_user=request.user, to_user=other) | Q(
            from_user=other, to_user=request.user),
        status=FriendRequest.ACCEPTED,
    ).delete()
    messages.info(request, _("%(name)s достар тізімінен алынды.") %
                  {"name": other.profile.display_name})
    return redirect(safe_next(request, "accounts:friends"))
