"""
AI сөздік: аударма Google Translate-тен (ол істемесе MyMemory-ден), ал түсіндірме,
мысалдар мен синонимдер AI провайдерінен (Gemini, OpenAI немесе Claude).
AI кілті жоқ болса, тек аударма сервисінің деректері көрсетіледі.
"""
import json
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.db.models import F
from django.utils.translation import gettext as _

from accounts.models import Language

from .models import WordLookup

logger = logging.getLogger(__name__)

TIMEOUT = 15
USER_AGENT = "Mozilla/5.0 (LinguaChat educational project)"

# Біздің код → Google Translate коды
GOOGLE_CODES = {"zh": "zh-CN"}
FROM_GOOGLE = {"zh-CN": "zh", "zh-TW": "zh", "iw": "he"}

FALLBACK_NAMES = {
    "kk": "Kazakh", "ru": "Russian", "en": "English", "de": "German", "fr": "French",
    "es": "Spanish", "it": "Italian", "pt": "Portuguese", "zh": "Chinese", "ko": "Korean",
    "ja": "Japanese", "tr": "Turkish", "ar": "Arabic", "uz": "Uzbek",
}


# urlopen желі қатесінде OSError, бұзық JSON-да ValueError лақтырады
NETWORK_ERRORS = (OSError, ValueError)


class LookupFailed(Exception):
    pass


_google_down_until = 0.0


def _request_json(url, payload=None, headers=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
    req.add_header("User-Agent", USER_AGENT)
    if data:
        req.add_header("Content-Type", "application/json")
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get(data, *path, default=None):
    """Ұя салынған тізімдерден қауіпсіз мән алу."""
    try:
        for key in path:
            data = data[key]
        return data if data is not None else default
    except (IndexError, KeyError, TypeError):
        return default


def language_name(code):
    lang = Language.objects.filter(code=code).first()
    if lang and lang.name_en:
        return lang.name_en
    return FALLBACK_NAMES.get(code, code)


def google_url(text, source, target):
    params = urllib.parse.urlencode(
        {"sl": GOOGLE_CODES.get(source, source), "tl": GOOGLE_CODES.get(target, target), "text": text, "op": "translate"}
    )
    return f"https://translate.google.com/?{params}"


def google_translate(text, target, source="auto", full=True):
    g_source = GOOGLE_CODES.get(source, source)
    g_target = GOOGLE_CODES.get(target, target)

    if settings.GOOGLE_TRANSLATE_API_KEY:
        payload = {"q": text, "target": g_target, "format": "text"}
        if source != "auto":
            payload["source"] = g_source
        url = "https://translation.googleapis.com/language/translate/v2?key=" + settings.GOOGLE_TRANSLATE_API_KEY
        data = _request_json(url, payload)
        item = _get(data, "data", "translations", 0, default={})
        detected = item.get("detectedSourceLanguage") or source
        return {
            "translation": item.get("translatedText", ""),
            "detected": FROM_GOOGLE.get(detected, detected),
            "transliteration": "",
            "alternatives": [],
            "definitions": [],
            "examples": [],
        }

    params = [("client", "gtx"), ("sl", g_source), ("tl", g_target), ("hl", g_target), ("q", text)]
    for dt in (("t", "rm", "bd", "md", "ex") if full else ("t",)):
        params.append(("dt", dt))
    url = "https://translate.googleapis.com/translate_a/single?" + urllib.parse.urlencode(params)
    data = _request_json(url)

    segments = _get(data, 0, default=[]) or []
    translation = "".join(seg[0] for seg in segments if isinstance(seg, list) and seg and isinstance(seg[0], str))
    transliteration = ""
    for seg in segments:
        if isinstance(seg, list) and len(seg) >= 4 and seg[0] is None and isinstance(seg[3], str):
            transliteration = seg[3]

    alternatives = []
    for entry in _get(data, 1, default=[]) or []:
        pos = _get(entry, 0, default="")
        words = [w for w in (_get(entry, 1, default=[]) or []) if isinstance(w, str)]
        if words:
            alternatives.append({"pos": pos, "words": words[:6]})

    definitions = []
    for entry in _get(data, 12, default=[]) or []:
        pos = _get(entry, 0, default="")
        for item in (_get(entry, 1, default=[]) or [])[:2]:
            text_def = _get(item, 0)
            if isinstance(text_def, str):
                definitions.append({"pos": pos, "text": text_def, "example": _get(item, 2, default="") or ""})

    examples = []
    for item in _get(data, 13, 0, default=[]) or []:
        sentence = _get(item, 0)
        if isinstance(sentence, str):
            examples.append(re.sub(r"</?b>", "", sentence))

    detected = _get(data, 2, default=source) or source
    return {
        "translation": translation,
        "detected": FROM_GOOGLE.get(detected, detected),
        "transliteration": transliteration,
        "alternatives": alternatives,
        "definitions": definitions[:4],
        "examples": examples[:3],
    }


def mymemory_translate(text, target, source="auto"):
    """MyMemory: кілтсіз тегін аударма (күніне ~5000 сөз)."""
    pair = f"{'Autodetect' if source == 'auto' else source}|{target}"
    data = _request_json("https://api.mymemory.translated.net/get?" + urllib.parse.urlencode({"q": text, "langpair": pair}))
    if str(data.get("responseStatus")) != "200":
        raise LookupFailed(data.get("responseDetails") or "MyMemory error")
    detected = _get(data, "responseData", "detectedLanguage") or source
    return {"translation": _get(data, "responseData", "translatedText", default=""), "detected": str(detected)[:2]}


def english_dictionary(word):
    """dictionaryapi.dev: ағылшын сөзінің анықтамасы мен мысалдары (Google-дың md/ex бөлігінің орнына)."""
    data = _request_json("https://api.dictionaryapi.dev/api/v2/entries/en/" + urllib.parse.quote(word))
    definitions, examples = [], []
    for meaning in _get(data, 0, "meanings", default=[]) or []:
        for d in (meaning.get("definitions") or [])[:2]:
            definitions.append({"pos": meaning.get("partOfSpeech", ""), "text": d.get("definition", ""), "example": d.get("example", "")})
            if d.get("example"):
                examples.append(d["example"])
    return definitions[:4], examples[:3]


def fallback_translate(text, target, source="auto"):
    """Google-мен бірдей пішінде нәтиже қайтарады, lookup() екеуін бірдей өңдейді."""
    mm = mymemory_translate(text, target, source)
    definitions, examples = [], []
    if mm["detected"] == "en" and " " not in text.strip():
        try:
            definitions, examples = english_dictionary(text.strip())
        except NETWORK_ERRORS as exc:
            logger.info("dictionaryapi.dev: %s", exc)
    alternatives = [{"pos": definitions[0]["pos"], "words": []}] if definitions else []
    return {**mm, "transliteration": "", "alternatives": alternatives, "definitions": definitions, "examples": examples}


def translate(text, target, source="auto", full=True):
    """Алдымен Google Translate, ол істемесе MyMemory. Қайтарады: (нәтиже, сервис атауы)."""
    global _google_down_until
    if time.monotonic() >= _google_down_until:
        try:
            return google_translate(text, target, source, full), "Google Translate"
        except NETWORK_ERRORS as exc:
            # әр сұраныста timeout күтпеу үшін Google-ды 5 минутқа өткізіп жібереміз
            _google_down_until = time.monotonic() + 300
            logger.warning("Google Translate қолжетімсіз (%s: %s), MyMemory қолданылады", type(exc).__name__, exc)
    return fallback_translate(text, target, source), "MyMemory"


def translate_lines(lines, target, source="auto"):
    """Бірнеше сөйлемді бір сұраныспен аудару."""
    if not lines:
        return []
    # аудармасы жоқ мысал да пайдалы, сондықтан қатеде бос жолдар қайтарамыз
    empty = [""] * len(lines)
    try:
        result = translate("\n".join(lines), target, source, full=False)[0]["translation"]
    except (*NETWORK_ERRORS, LookupFailed):
        return empty
    parts = [p.strip() for p in result.split("\n")]
    return parts if len(parts) == len(lines) else empty


def active_provider():
    provider = settings.AI_PROVIDER
    if provider == "none":
        return None
    keys = {
        "gemini": settings.GEMINI_API_KEY,
        "openai": settings.OPENAI_API_KEY,
        "anthropic": settings.ANTHROPIC_API_KEY,
    }
    if provider in keys:
        return provider if keys[provider] else None
    for name in ("gemini", "openai", "anthropic"):
        if keys[name]:
            return name
    return None


PROVIDER_LABELS = {"gemini": "Gemini AI", "openai": "OpenAI", "anthropic": "Claude AI"}


def _build_prompt(text, source_name, target_name, context, hint):
    lines = [
        "You are a friendly language tutor inside the LinguaChat language-exchange app.",
        f"The learner's native language is {target_name}.",
        f'They want to understand this {source_name} word or phrase: "{text}".',
    ]
    if context:
        lines.append(f'It appeared in this chat message: "{context}". Explain the meaning used in this context.')
    if hint:
        lines.append(f'Google Translate suggests: "{hint}". Correct it if it is wrong.')
    lines += [
        "Answer ONLY with valid JSON, no markdown, using exactly these keys:",
        "{",
        '  "detected_language": "ISO 639-1 code of the word\'s language",',
        f'  "translation": "the best translation into {target_name}",',
        f'  "alternatives": ["up to 4 other possible translations into {target_name}"],',
        '  "transcription": "IPA for English/European words or romanization for Asian scripts, empty if not useful",',
        f'  "part_of_speech": "part of speech, written in {target_name}",',
        f'  "meaning": "1-2 short sentences explaining the meaning, written in {target_name}",',
        '  "examples": [{"text": "short natural sentence in the word\'s language using it", '
        f'"translation": "its translation into {target_name}"}}],',
        '  "synonyms": ["up to 4 synonyms in the word\'s language"],',
        f'  "tip": "one short usage tip or common mistake, written in {target_name}"',
        "}",
        "Give exactly 3 examples, simple enough for A2-B1 learners.",
    ]
    return "\n".join(lines)


def _extract_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("JSON табылмады")
    return json.loads(match.group(0))


def _call_gemini(prompt):
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
        f"?key={settings.GEMINI_API_KEY}"
    )
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"},
    }
    data = _request_json(url, payload)
    parts = _get(data, "candidates", 0, "content", "parts", default=[]) or []
    return "".join(p.get("text", "") for p in parts if isinstance(p, dict))


def _call_openai(prompt):
    url = settings.OPENAI_BASE_URL.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.4,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You are a helpful language tutor. Reply with JSON only."},
            {"role": "user", "content": prompt},
        ],
    }
    data = _request_json(url, payload, {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"})
    return _get(data, "choices", 0, "message", "content", default="")


def _call_anthropic(prompt):
    payload = {
        "model": settings.ANTHROPIC_MODEL,
        "max_tokens": 900,
        "messages": [{"role": "user", "content": prompt}],
    }
    headers = {"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"}
    data = _request_json("https://api.anthropic.com/v1/messages", payload, headers)
    blocks = data.get("content", []) if isinstance(data, dict) else []
    return "".join(b.get("text", "") for b in blocks if isinstance(b, dict))


CALLERS = {"gemini": _call_gemini, "openai": _call_openai, "anthropic": _call_anthropic}


def ai_explain(text, source, target, context="", hint=""):
    provider = active_provider()
    if not provider:
        return None, None
    source_name = "foreign-language" if source == "auto" else language_name(source)
    prompt = _build_prompt(text, source_name, language_name(target), context, hint)
    try:
        raw = CALLERS[provider](prompt)
        return _extract_json(raw), provider
    except urllib.error.HTTPError as exc:
        logger.warning("AI (%s) HTTP қатесі %s: %s", provider, exc.code, exc.read()[:300])
    except NETWORK_ERRORS as exc:
        logger.warning("AI (%s) қатесі: %s", provider, exc)
    return None, provider


def _clean_list(value, limit):
    if not isinstance(value, list):
        return []
    return [str(v).strip() for v in value if str(v).strip()][:limit]


def lookup(text, source="auto", target="kk", context=""):
    """Сөзді/тіркесті аударып, түсіндірме мен мысалдар қайтарады."""
    text = text.strip()
    key_text = text.lower()[:200]
    use_cache = not context  # контекстке тәуелді түсіндірмелерді кэштемейміз

    if use_cache:
        cached = WordLookup.objects.filter(text=key_text, source=source, target=target).first()
        if cached:
            WordLookup.objects.filter(pk=cached.pk).update(hits=F("hits") + 1)
            return {**cached.data, "cached": True}

    base, service = None, None
    try:
        base, service = translate(text, target, source)
    except (*NETWORK_ERRORS, LookupFailed) as exc:
        logger.warning("Аударма сервистері қолжетімсіз: %s: %s", type(exc).__name__, exc)

    detected = source if source != "auto" else (base or {}).get("detected", "auto")
    ai, provider = ai_explain(text, detected, target, context, (base or {}).get("translation", ""))

    if not base and not ai:
        raise LookupFailed(_("Аударма сервисі қазір қолжетімсіз. Интернет байланысын тексеріп, кейін қайталаңыз."))

    base = base or {}
    ai = ai or {}
    if detected == "auto":
        detected = str(ai.get("detected_language") or "auto")[:5]

    # Мысалдар: AI берсе соны, әйтпесе аударма сервисінің мысалдарын аударамыз
    examples = []
    for item in ai.get("examples") or []:
        if isinstance(item, dict) and item.get("text"):
            examples.append({"text": str(item["text"]), "translation": str(item.get("translation", ""))})
    if not examples and base.get("examples"):
        sentences = base["examples"]
        for sentence, tr in zip(sentences, translate_lines(sentences, target, detected if detected != "auto" else "auto")):
            examples.append({"text": sentence, "translation": tr})
    if not examples and base.get("definitions"):
        defs = [d["example"] for d in base["definitions"] if d.get("example")]
        for sentence, tr in zip(defs, translate_lines(defs, target)):
            examples.append({"text": sentence, "translation": tr})

    alternatives = _clean_list(ai.get("alternatives"), 5)
    if not alternatives:
        for entry in base.get("alternatives", []):
            alternatives.extend(entry["words"])
    translation = (ai.get("translation") or base.get("translation") or "").strip()
    alternatives = [a for a in dict.fromkeys(alternatives) if a.lower() != translation.lower()][:6]

    meaning = (ai.get("meaning") or "").strip()
    if not meaning and base.get("definitions"):
        defs = [d["text"] for d in base["definitions"][:2]]
        translated = translate_lines(defs, target)
        meaning = " ".join(t or d for d, t in zip(defs, translated))

    pos = (ai.get("part_of_speech") or "").strip()
    if not pos and base.get("alternatives"):
        pos = base["alternatives"][0].get("pos", "")

    providers = []
    if base:
        providers.append(service)
    if ai:
        providers.append(PROVIDER_LABELS.get(provider, "AI"))

    result = {
        "text": text,
        "source": detected,
        "source_name": language_name(detected) if detected != "auto" else "",
        "target": target,
        "translation": translation,
        "alternatives": alternatives,
        "transcription": (ai.get("transcription") or base.get("transliteration") or "").strip(),
        "part_of_speech": pos,
        "meaning": meaning,
        "examples": examples[:3],
        "synonyms": _clean_list(ai.get("synonyms"), 5),
        "tip": (ai.get("tip") or "").strip(),
        "providers": providers,
        "ai_enabled": bool(ai),
        "google_url": google_url(text, detected if detected != "auto" else "auto", target),
    }

    if use_cache and translation:
        WordLookup.objects.update_or_create(
            text=key_text, source=source, target=target, defaults={"data": result}
        )
    return result
