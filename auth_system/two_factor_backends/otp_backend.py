from __future__ import annotations

from .common import SharedOtpBackend


class DjangoOtpBackend(SharedOtpBackend):
    """Wrapper backend for django-otp."""

    backend_name = "otp"
    plugin_module_name = "django_otp"

