from django.utils.http import url_has_allowed_host_and_scheme


def safe_next(request, default):
    """POST/GET ішіндегі next немесе Referer адресіне қауіпсіз қайтару."""
    for target in (request.POST.get("next"), request.GET.get("next"), request.META.get("HTTP_REFERER")):
        if target and url_has_allowed_host_and_scheme(
            target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return target
    return default
