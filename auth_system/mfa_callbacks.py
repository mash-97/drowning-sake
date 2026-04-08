from django.conf import settings
from django.shortcuts import redirect


def mfa_login_callback(request, username=None):
    """Finalize django-mfa2 flow by redirecting to stored next path or profile."""
    next_path = request.session.pop("mfa_next", None) or request.GET.get("next")
    if next_path:
        return redirect(next_path)
    return redirect(getattr(settings, "LOGIN_REDIRECT_URL", "profile:view"))

