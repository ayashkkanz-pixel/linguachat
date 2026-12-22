"""Тілдік серіктестердің сәйкестігін есептеу."""
from .models import UserLanguage


def language_sets(user):
    """(ана тілі, үйреніп жүрген тілдері, еркін сөйлейтін тілдері) — id жиындары."""
    profile = user.profile
    native = {profile.native_language_id} if profile.native_language_id else set()
    learning, speaks = set(), set(native)
    for item in user.user_languages.all():
        if item.kind == UserLanguage.KIND_LEARNING:
            learning.add(item.language_id)
        else:
            speaks.add(item.language_id)
    return native, learning, speaks


def interests_set(user):
    return {item.lower() for item in user.profile.interests_list()}


def match_info(me_sets, me_interests, other, languages):
    """
    Екі пайдаланушының қаншалықты сәйкес келетінін есептейді.
    languages — {id: Language} сөздігі (атауларын көрсету үшін).
    """
    _, my_learning, my_speaks = me_sets
    _, other_learning, other_speaks = language_sets(other)

    can_help_me = my_learning & other_speaks       # ол маған үйрете алады
    i_can_help = other_learning & my_speaks        # мен оған үйрете аламын
    common_interests = sorted(me_interests & interests_set(other))

    score = 3 * len(can_help_me) + 3 * len(i_can_help) + len(common_interests)
    perfect = bool(can_help_me and i_can_help)
    if perfect:
        score += 3

    return {
        "score": score,
        "perfect": perfect,
        "can_help_me": [languages[i] for i in can_help_me if i in languages],
        "i_can_help": [languages[i] for i in i_can_help if i in languages],
        "common_interests": common_interests,
    }
