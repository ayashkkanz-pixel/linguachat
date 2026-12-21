import json
import random

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from accounts.models import Language
from core.utils import safe_next

from . import ai
from .forms import SavedWordForm
from .models import SavedWord


def _is_ajax(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest"


def default_target(user):
    native = user.profile.native_language
    return native.code if native else "kk"


@login_required
def word_list(request):
    words = SavedWord.objects.filter(user=request.user).select_related("language")
    all_words = words

    language_id = request.GET.get("language") or ""
    status = request.GET.get("status") or ""
    query = (request.GET.get("q") or "").strip()
    if language_id.isdigit():
        words = words.filter(language_id=int(language_id))
    if status == "learned":
        words = words.filter(is_learned=True)
    elif status == "new":
        words = words.filter(is_learned=False)
    if query:
        words = words.filter(Q(word__icontains=query) | Q(translation__icontains=query))

    total = all_words.count()
    learned = all_words.filter(is_learned=True).count()
    by_language = (
        all_words.values("language__id", "language__name", "language__flag")
        .annotate(total=Count("id"), learned=Count("id", filter=Q(is_learned=True)))
        .order_by("-total")
    )

    context = {
        "form": SavedWordForm(user=request.user),
        "words": words,
        "stats": {
            "total": total,
            "learned": learned,
            "new": total - learned,
            "percent": round(learned * 100 / total) if total else 0,
        },
        "by_language": by_language,
        "filters": {"language": language_id, "status": status, "q": query},
        "language_codes": {str(lang.pk): lang.code for lang in Language.objects.all()},
        "ai_provider": ai.PROVIDER_LABELS.get(ai.active_provider()),
    }
    return render(request, "learning/words.html", context)


@login_required
@require_POST
def word_add(request):
    data = request.POST.copy()
    if not data.get("language") and data.get("language_code"):
        lang = Language.objects.filter(code=data["language_code"]).first()
        if lang:
            data["language"] = str(lang.pk)
    form = SavedWordForm(data, user=request.user)
    if form.is_valid():
        word = form.save(commit=False)
        word.user = request.user
        word.save()
        if _is_ajax(request):
            return JsonResponse({"ok": True, "id": word.id, "message": _("«%(word)s» сөздікке қосылды.") % {"word": word.word}})
        messages.success(request, _("«%(word)s» сөздікке қосылды.") % {"word": word.word})
    else:
        if _is_ajax(request):
            return JsonResponse({"ok": False, "error": _("Сөз бен аударманы толтырыңыз.")}, status=400)
        messages.error(request, _("Сөз бен аударманы толтырыңыз."))
    return redirect(safe_next(request, "learning:words"))


@login_required
def word_edit(request, pk):
    word = get_object_or_404(SavedWord, pk=pk, user=request.user)
    form = SavedWordForm(request.POST or None, instance=word)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Сөз жаңартылды."))
        return redirect("learning:words")
    context = {
        "form": form,
        "word": word,
        "language_codes": {str(lang.pk): lang.code for lang in Language.objects.all()},
    }
    return render(request, "learning/word_edit.html", context)


@login_required
@require_POST
def word_toggle(request, pk):
    word = get_object_or_404(SavedWord, pk=pk, user=request.user)
    word.is_learned = not word.is_learned
    word.save(update_fields=["is_learned"])
    return redirect(safe_next(request, "learning:words"))


@login_required
@require_POST
def word_delete(request, pk):
    word = get_object_or_404(SavedWord, pk=pk, user=request.user)
    word.delete()
    messages.info(request, _("«%(word)s» өшірілді.") % {"word": word.word})
    return redirect(safe_next(request, "learning:words"))


@login_required
def practice(request):
    """Флэш-карточкалар және тест режимі."""
    base = SavedWord.objects.filter(user=request.user).select_related("language")
    pool = list(base.filter(is_learned=False)) or list(base)
    random.shuffle(pool)
    cards = [w.to_dict() for w in pool[:15]]
    translations = sorted({w.translation for w in base})
    return render(
        request,
        "learning/practice.html",
        {"cards": cards, "translations": translations, "has_words": base.exists()},
    )


@login_required
@require_POST
def word_review(request, pk):
    word = get_object_or_404(SavedWord, pk=pk, user=request.user)
    word.review_count += 1
    if request.POST.get("result") == "known":
        word.is_learned = True
    word.save(update_fields=["review_count", "is_learned"])
    return JsonResponse({"ok": True, "is_learned": word.is_learned, "review_count": word.review_count})


@login_required
def translator(request):
    context = {
        "languages": Language.objects.all(),
        "default_target": default_target(request.user),
        "ai_provider": ai.PROVIDER_LABELS.get(ai.active_provider()),
    }
    return render(request, "learning/translator.html", context)


@login_required
@require_POST
def ai_lookup(request):
    """JSON API: {text, source, target, context} → аударма, түсіндірме, мысалдар."""
    try:
        payload = json.loads(request.body or b"{}")
    except ValueError:
        payload = request.POST
    text = str(payload.get("text") or "").strip()[:200]
    if not text:
        return JsonResponse({"ok": False, "error": _("Сөз немесе сөйлем енгізіңіз.")}, status=400)

    source = str(payload.get("source") or "auto").strip()
    if source.isdigit():
        source = Language.objects.filter(pk=int(source)).values_list("code", flat=True).first() or "auto"
    target = str(payload.get("target") or default_target(request.user)).strip()
    if target.isdigit():
        target = Language.objects.filter(pk=int(target)).values_list("code", flat=True).first() or "kk"
    if source == target:
        target = "en" if source != "en" else "kk"
    context = str(payload.get("context") or "").strip()[:500]

    # Қарапайым лимит: бір пайдаланушыға минутына N сұраныс
    key = f"ai-lookup:{request.user.pk}:{timezone.now():%Y%m%d%H%M}"
    count = cache.get_or_set(key, 0, 70)
    if count >= settings.AI_REQUESTS_PER_MINUTE:
        return JsonResponse({"ok": False, "error": _("Сұраныс тым көп. Бір минуттан кейін қайталаңыз.")}, status=429)
    cache.set(key, count + 1, 70)

    try:
        data = ai.lookup(text, source, target, context)
    except ai.LookupFailed as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=502)

    if data.get("source") and data["source"] != "auto":
        lang = Language.objects.filter(code=data["source"]).first()
        data["source_label"] = str(lang) if lang else data.get("source_name", "")
    target_lang = Language.objects.filter(code=target).first()
    data["target_label"] = str(target_lang) if target_lang else target
    return JsonResponse({"ok": True, "data": data})
