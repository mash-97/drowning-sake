from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class EnrollmentPayload:
    qr_code_data_uri: str | None = None
    secret_key: str | None = None
    metadata: dict[str, Any] | None = None


class TwoFactorBackend(ABC):
    """Adapter contract for plugin-specific 2FA operations."""

    @abstractmethod
    def is_2fa_enabled(self, user) -> bool:
        raise NotImplementedError

    @abstractmethod
    def start_totp_enrollment(self, user, request_context=None) -> EnrollmentPayload:
        raise NotImplementedError

    @abstractmethod
    def confirm_totp_enrollment(self, user, token: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def disable_2fa(self, user, hard_reset: bool = True) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def generate_backup_codes(self, user) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def verify_backup_code(self, user, code: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def list_devices(self, user) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def delete_device(self, user, device_id: int) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def reset_user_2fa(self, user, revoke_devices: bool = True) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_backup_codes_count(self, user) -> int:
        raise NotImplementedError

    @abstractmethod
    def get_login_url_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def is_second_factor_verified(self, request, user) -> bool:
        raise NotImplementedError

    @abstractmethod
    def begin_second_factor_challenge(self, request, user, next_path: str):
        raise NotImplementedError

    @abstractmethod
    def get_exempt_path_prefixes(self) -> list[str]:
        raise NotImplementedError

