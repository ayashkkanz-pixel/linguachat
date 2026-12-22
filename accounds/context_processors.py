from .friends import incoming_count


def friend_requests(request):
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {"friend_requests_total": incoming_count(user)}
