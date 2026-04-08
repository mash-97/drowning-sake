from __future__ import annotations

from urllib.parse import urlencode

from django.shortcuts import redirect
from django.urls import reverse

from .common import SharedOtpBackend


class DjangoTwoFactorAuthBackend(SharedOtpBackend):
    """Wrapper backend for django-two-factor-auth."""

    backend_name = "two_factor_auth"
    plugin_module_name = "two_factor"

    def get_login_url_name(self) -> str:
        return "two_factor:login"

    def is_second_factor_verified(self, request, user) -> bool:
        is_verified = getattr(user, "is_verified", None)
        return bool(callable(is_verified) and is_verified())

    def begin_second_factor_challenge(self, request, user, next_path: str):
        query = urlencode({"next": next_path})
        return redirect(f"{reverse(self.get_login_url_name())}?{query}")

    def get_exempt_path_prefixes(self) -> list[str]:
        return ["/two-factor/"]

