from django.conf import settings
from django.shortcuts import redirect


def mfa_login_callback(request, username=None):
    """Finalize mfa flow by redirecting back to next path or default profile page."""
    next_path = request.GET.get('next') or request.session.pop('mfa_next', None)
    if next_path:
        return redirect(next_path)
    return redirect(getattr(settings, 'LOGIN_REDIRECT_URL', 'profile:view'))

