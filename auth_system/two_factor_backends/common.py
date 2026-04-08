from __future__ import annotations

import base64
import io
from urllib.parse import urlencode
from typing import Any

import qrcode
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice
from django_otp.util import random_hex

from auth_system.models import UserProfile

from .base import EnrollmentPayload, TwoFactorBackend


class SharedOtpBackend(TwoFactorBackend):
    backend_name = "shared"

    def is_2fa_enabled(self, user) -> bool:
        return TOTPDevice.objects.filter(user=user, confirmed=True).exists()

    def start_totp_enrollment(self, user, request_context=None) -> EnrollmentPayload:
        device, _ = TOTPDevice.objects.get_or_create(
            user=user,
            name="default",
            defaults={"confirmed": False},
        )

        qr = qrcode.QRCode()
        qr.add_data(device.config_url)
        qr.make()
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")

        return EnrollmentPayload(
            qr_code_data_uri=f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}",
            secret_key=device.key,
            metadata={"device_name": device.name, "backend": self.backend_name},
        )

    def confirm_totp_enrollment(self, user, token: str) -> bool:
        try:
            device = TOTPDevice.objects.get(user=user, name="default")
        except TOTPDevice.DoesNotExist:
            return False

        if not device.verify_token(token):
            return False

        device.confirmed = True
        device.save(update_fields=["confirmed"])

        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.totp_verified = True
        profile.last_totp_setup = timezone.now()
        profile.save(update_fields=["totp_verified", "last_totp_setup", "updated_at"])
        return True

    def disable_2fa(self, user, hard_reset: bool = True) -> dict[str, Any]:
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.two_fa_enforced = False
        profile.totp_verified = False
        profile.save(update_fields=["two_fa_enforced", "totp_verified", "updated_at"])

        if hard_reset:
            TOTPDevice.objects.filter(user=user).delete()
            StaticDevice.objects.filter(user=user).delete()

        return {"disabled": True, "hard_reset": hard_reset, "backend": self.backend_name}

    def generate_backup_codes(self, user) -> list[str]:
        backup_device, _ = StaticDevice.objects.get_or_create(
            user=user,
            name="backup",
            defaults={"confirmed": True},
        )
        backup_device.confirmed = True
        backup_device.save(update_fields=["confirmed"])
        backup_device.token_set.all().delete()

        codes: list[str] = []
        for _ in range(10):
            code = random_hex(8)
            StaticToken.objects.create(device=backup_device, token=code)
            codes.append(code)
        return codes

    def verify_backup_code(self, user, code: str) -> bool:
        backup_device = StaticDevice.objects.filter(user=user, name="backup", confirmed=True).first()
        if not backup_device:
            return False

        token = backup_device.token_set.filter(token=code).first()
        if not token:
            return False

        token.delete()
        return True

    def list_devices(self, user) -> list[dict[str, Any]]:
        devices = TOTPDevice.objects.filter(user=user).order_by("name", "id")
        return [
            {
                "id": device.id,
                "name": device.name,
                "confirmed": device.confirmed,
                "created_at": device.created_at,
                "last_used_at": device.last_used_at,
            }
            for device in devices
        ]

    def delete_device(self, user, device_id: int) -> dict[str, Any]:
        device = TOTPDevice.objects.filter(user=user, pk=device_id).first()
        if not device:
            return {"deleted": False, "device_id": device_id, "was_last_device": False}

        was_last_device = TOTPDevice.objects.filter(user=user).count() == 1
        device_name = device.name
        device.delete()
        return {
            "deleted": True,
            "device_id": device_id,
            "device_name": device_name,
            "was_last_device": was_last_device,
        }

    def reset_user_2fa(self, user, revoke_devices: bool = True) -> dict[str, Any]:
        return self.disable_2fa(user, hard_reset=revoke_devices)

    def get_backup_codes_count(self, user) -> int:
        backup_device = StaticDevice.objects.filter(user=user, name="backup", confirmed=True).first()
        if not backup_device:
            return 0
        return backup_device.token_set.count()

    def get_login_url_name(self) -> str:
        return "login"

    def is_second_factor_verified(self, request, user) -> bool:
        return True

    def begin_second_factor_challenge(self, request, user, next_path: str):
        query = urlencode({"next": next_path})
        return redirect(f"{reverse(self.get_login_url_name())}?{query}")

    def get_exempt_path_prefixes(self) -> list[str]:
        return []

