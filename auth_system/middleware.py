from urllib.parse import urlencode

from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from mfa.helpers import is_mfa
from mfa.models import User_Keys
from mfa.views import verify as mfa_verify

from .models import GlobalTwoFactorSettings, UserProfile


class TwoFactorEnforcementMiddleware:
    """Enforce 2FA enrollment/verification based on global policy settings."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)

        if not user or not user.is_authenticated:
            return self.get_response(request)

        if self._is_exempt_path(request.path, user.id):
            return self.get_response(request)

        settings_obj = GlobalTwoFactorSettings.get_settings()

        if not self._is_2fa_required(user, settings_obj):
            return self.get_response(request)

        has_confirmed_device = User_Keys.objects.filter(
            username=user.username,
            key_type="TOTP",
            enabled=True,
        ).exists()

        if not has_confirmed_device:
            return redirect("profile:setup_totp", user_id=user.id)

        if not is_mfa(request):
            request.session["mfa_next"] = request.get_full_path()
            response = mfa_verify(request, user.username)
            if response:
                return response
            query = urlencode({"next": request.get_full_path()})
            return redirect(f"{reverse('login')}?{query}")

        return self.get_response(request)

    @staticmethod
    def _is_2fa_required(user, settings_obj):
        profile, _ = UserProfile.objects.get_or_create(user=user)

        if profile.two_fa_enforced:
            return True

        if user.is_staff and settings_obj.require_totp_on_admin:
            return True

        if not settings_obj.enforce_2fa_globally:
            return False

        if settings_obj.grace_period_days <= 0:
            return True

        account_age_days = (timezone.now().date() - user.date_joined.date()).days
        return account_age_days >= settings_obj.grace_period_days

    @staticmethod
    def _is_exempt_path(path, user_id):
        exempt_exact_paths = {
            reverse("index"),
            reverse("login"),
            reverse("logout"),
        }

        exempt_prefixes = {
            reverse("profile:setup_totp", kwargs={"user_id": user_id}),
            reverse("profile:totp_settings", kwargs={"user_id": user_id}),
            reverse("profile:show_backup_codes", kwargs={"user_id": user_id}),
        }

        if path in exempt_exact_paths:
            return True

        for prefix in exempt_prefixes:
            if path.startswith(prefix):
                return True

        if path.startswith('/mfa/'):
            return True

        return path.startswith("/static/") or path.startswith("/media/")

