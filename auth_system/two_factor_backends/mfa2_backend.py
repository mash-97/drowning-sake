from __future__ import annotations

import base64
import io
import random
import string
from importlib.util import find_spec
from typing import Any

import pyotp
import qrcode
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

try:
    from mfa.helpers import is_mfa
    from mfa.models import User_Keys
    from mfa.views import verify as mfa_verify
    MFA_AVAILABLE = True
except Exception:  # pragma: no cover - defensive fallback for non-mfa environments
    MFA_AVAILABLE = False
    is_mfa = None
    User_Keys = None
    mfa_verify = None

from auth_system.models import UserProfile

from .base import EnrollmentPayload
from .common import SharedOtpBackend


class DjangoMfa2Backend(SharedOtpBackend):
    """Wrapper backend for django-mfa2 when available, with shared fallback behavior."""

    backend_name = "mfa2"
    plugin_module_name = "mfa"
    plugin_module_candidates = ("mfa2", "django_mfa2")
    plugin_available = MFA_AVAILABLE or any(find_spec(name) for name in plugin_module_candidates)

    def _ensure_available(self):
        return MFA_AVAILABLE and User_Keys is not None

    def is_2fa_enabled(self, user) -> bool:
        if not self._ensure_available():
            return super().is_2fa_enabled(user)
        return User_Keys.objects.filter(username=user.username, key_type="TOTP", enabled=True).exists()

    def start_totp_enrollment(self, user, request_context=None) -> EnrollmentPayload:
        if not self._ensure_available():
            return super().start_totp_enrollment(user, request_context)
        secret_key = pyotp.random_base32()
        User_Keys.objects.create(
            username=user.username,
            key_type="TOTP",
            enabled=False,
            properties={"secret_key": secret_key},
        )

        qr_uri = pyotp.totp.TOTP(secret_key).provisioning_uri(str(user.username), issuer_name="drowning_sake")
        qr = qrcode.QRCode()
        qr.add_data(qr_uri)
        qr.make()
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")

        return EnrollmentPayload(
            qr_code_data_uri=f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}",
            secret_key=secret_key,
            metadata={"backend": self.backend_name},
        )

    def confirm_totp_enrollment(self, user, token: str) -> bool:
        if not self._ensure_available():
            return super().confirm_totp_enrollment(user, token)
        pending_key = User_Keys.objects.filter(
            username=user.username,
            key_type="TOTP",
            enabled=False,
        ).order_by("-added_on").first()
        if not pending_key:
            return False

        secret_key = (pending_key.properties or {}).get("secret_key")
        if not secret_key:
            return False

        totp = pyotp.TOTP(secret_key)
        if not totp.verify(token, valid_window=1):
            return False

        pending_key.enabled = True
        pending_key.last_used = timezone.now()
        pending_key.save(update_fields=["enabled", "last_used"])

        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.totp_verified = True
        profile.last_totp_setup = timezone.now()
        profile.save(update_fields=["totp_verified", "last_totp_setup", "updated_at"])
        return True

    def disable_2fa(self, user, hard_reset: bool = True) -> dict[str, Any]:
        if not self._ensure_available():
            return super().disable_2fa(user, hard_reset)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.two_fa_enforced = False
        profile.totp_verified = False
        profile.save(update_fields=["two_fa_enforced", "totp_verified", "updated_at"])

        if hard_reset:
            User_Keys.objects.filter(username=user.username, key_type__in=["TOTP", "RECOVERY"]).delete()

        return {"disabled": True, "hard_reset": hard_reset, "backend": self.backend_name}

    def generate_backup_codes(self, user) -> list[str]:
        if not self._ensure_available():
            return super().generate_backup_codes(user)
        User_Keys.objects.filter(username=user.username, key_type="RECOVERY").delete()
        clear_codes: list[str] = []
        hashed_codes: list[str] = []
        for _ in range(5):
            code = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(5)) + "-" + "".join(
                random.choice(string.ascii_letters + string.digits) for _ in range(5)
            )
            clear_codes.append(code)
            hashed_codes.append(make_password(code))

        User_Keys.objects.create(
            username=user.username,
            key_type="RECOVERY",
            enabled=True,
            properties={"secret_keys": hashed_codes},
        )
        return clear_codes

    def verify_backup_code(self, user, code: str) -> bool:
        if not self._ensure_available():
            return super().verify_backup_code(user, code)
        recovery_key = User_Keys.objects.filter(username=user.username, key_type="RECOVERY", enabled=True).first()
        if not recovery_key:
            return False

        hashed_codes = list((recovery_key.properties or {}).get("secret_keys", []))
        for idx, hashed_code in enumerate(hashed_codes):
            if check_password(code, hashed_code):
                del hashed_codes[idx]
                recovery_key.properties["secret_keys"] = hashed_codes
                recovery_key.save(update_fields=["properties"])
                return True
        return False

    def list_devices(self, user) -> list[dict[str, Any]]:
        if not self._ensure_available():
            return super().list_devices(user)
        keys = User_Keys.objects.filter(username=user.username, key_type="TOTP", enabled=True).order_by("id")
        return [
            {
                "id": key.id,
                "name": f"mfa2-totp-{key.id}",
                "confirmed": True,
                "created_at": key.added_on,
                "last_used_at": key.last_used,
            }
            for key in keys
        ]

    def delete_device(self, user, device_id: int) -> dict[str, Any]:
        if not self._ensure_available():
            return super().delete_device(user, device_id)
        key = User_Keys.objects.filter(username=user.username, key_type="TOTP", pk=device_id).first()
        if not key:
            return {"deleted": False, "device_id": device_id, "was_last_device": False}

        was_last_device = User_Keys.objects.filter(username=user.username, key_type="TOTP", enabled=True).count() == 1
        key.delete()
        return {
            "deleted": True,
            "device_id": device_id,
            "device_name": f"mfa2-totp-{device_id}",
            "was_last_device": was_last_device,
        }

    def get_backup_codes_count(self, user) -> int:
        if not self._ensure_available():
            return super().get_backup_codes_count(user)
        recovery_key = User_Keys.objects.filter(username=user.username, key_type="RECOVERY", enabled=True).first()
        if not recovery_key:
            return 0
        return len((recovery_key.properties or {}).get("secret_keys", []))

    def get_login_url_name(self) -> str:
        return "login"

    def is_second_factor_verified(self, request, user) -> bool:
        if not self._ensure_available() or is_mfa is None:
            return True
        return bool(is_mfa(request))

    def begin_second_factor_challenge(self, request, user, next_path: str):
        if not self._ensure_available() or mfa_verify is None:
            return super().begin_second_factor_challenge(request, user, next_path)
        request.session["mfa_next"] = next_path
        return mfa_verify(request, user.username)

    def get_exempt_path_prefixes(self) -> list[str]:
        return ["/mfa/"]

