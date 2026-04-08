from __future__ import annotations

import os

from django.conf import settings

from .mfa2_backend import DjangoMfa2Backend
from .otp_backend import DjangoOtpBackend
from .two_factor_auth_backend import DjangoTwoFactorAuthBackend


def get_two_factor_backend(plugin_name: str | None = None):
    selected = (plugin_name or getattr(settings, "TWO_FA_PLUGIN", os.getenv("TWO_FA_PLUGIN", "two_factor_auth"))).strip().lower()

    if selected == "two_factor_auth":
        return DjangoTwoFactorAuthBackend()
    if selected == "otp":
        return DjangoOtpBackend()
    if selected == "mfa2":
        return DjangoMfa2Backend()

    raise ValueError(
        f"Unsupported TWO_FA_PLUGIN value: {selected}. Expected one of: two_factor_auth, otp, mfa2"
    )


