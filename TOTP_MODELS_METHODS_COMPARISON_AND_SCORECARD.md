# TOTP Models/Methods Outline + 2FA Library Comparison

Project context: `auth_system` routes under `/profile/` and adapter-based backend in `auth_system/two_factor_backends/`.

## Task Scope

This document explains:
1. How `TOTPDevice`, `StaticDevice`, and `StaticToken` are used for TOTP control.
2. View-by-view mapping of functionality, models, and methods.
3. Practical difference between `django-two-factor-auth` and `django-otp` in this project.
4. A 1-page decision scorecard (security, complexity, maintainability, UX, ops).

---

## 1) Core TOTP Entities and What They Control

## `TOTPDevice` (from `django_otp.plugins.otp_totp.models`)
Primary device entity for app-based TOTP.

Main methods/fields used:
- `TOTPDevice.objects.get_or_create(user=..., name='default', defaults={'confirmed': False})`
- `TOTPDevice.objects.filter(user=..., confirmed=True).exists()`
- `device.verify_token(token)`
- `device.config_url` (QR provisioning URI)
- `device.key` (manual setup secret)
- `device.save(update_fields=['confirmed'])`
- `TOTPDevice.objects.filter(...).delete()`
- `TOTPDevice.objects.filter(...).count()`

Functionally controls:
- whether user has active TOTP
- TOTP enrollment state (pending/confirmed)
- token verification and device lifecycle

## `StaticDevice` (from `django_otp.plugins.otp_static.models`)
Container device for backup/recovery codes.

Main methods/fields used:
- `StaticDevice.objects.get_or_create(user=..., name='backup', defaults={'confirmed': True})`
- `backup_device.save(update_fields=['confirmed'])`
- `backup_device.token_set.all().delete()`
- `StaticDevice.objects.filter(...).delete()`

Functionally controls:
- backup-code namespace per user
- regeneration lifecycle (invalidate old backup codes)

## `StaticToken` (from `django_otp.plugins.otp_static.models`)
Single-use backup codes bound to `StaticDevice`.

Main methods/fields used:
- `StaticToken.objects.create(device=backup_device, token=code)`
- `backup_device.token_set.filter(token=code).first()`
- `token.delete()` after use
- `backup_device.token_set.count()`

Functionally controls:
- single-use recovery fallback during challenge/verification

---

## 2) View-by-View Functional Mapping (Current Project)

Routes reference: `auth_system/urls.py`.

### `profile_view` (`/profile/` and `/profile/<user_id>/`)
Purpose:
- Show profile summary + 2FA status context.

Uses:
- Adapter: `backend.list_devices(user)`, `backend.get_backup_codes_count(user)`, `backend.is_2fa_enabled(user)`
- Profile model: `UserProfile.objects.get_or_create(user=...)`

### `profile_edit_view` (`/profile/<user_id>/edit/`)
Purpose:
- Edit basic user profile.

Uses:
- `UserProfileForm`
- `log_audit_event(..., 'PROFILE_UPDATED')`

2FA coupling:
- None directly.

### `setup_totp_view` (`/profile/<user_id>/setup-totp/`)
Purpose:
- TOTP enrollment start + confirmation.

Uses:
- Adapter `start_totp_enrollment(...)`:
  - typically creates or fetches `TOTPDevice`
  - builds QR via `config_url`
- Adapter `confirm_totp_enrollment(...)`:
  - calls `verify_token`
  - marks device confirmed
- Adapter `generate_backup_codes(...)`:
  - creates/refreshes `StaticDevice` + `StaticToken`
- Profile update: `totp_verified`, `last_totp_setup`
- Audit: `2FA_SETUP`

### `show_backup_codes_view` (`/profile/<user_id>/show-backup-codes/`)
Purpose:
- One-time display of generated backup codes.

Uses:
- Session key `backup_codes`
- No direct model calls.

### `totp_settings_view` (`/profile/<user_id>/settings/`)
Purpose:
- Show 2FA enabled state and device list.

Uses:
- Adapter `list_devices(user)`
- Adapter `is_2fa_enabled(user)`
- Profile model read

### `disable_totp_view` (`/profile/<user_id>/disable-totp/`)
Purpose:
- Disable user 2FA and revoke factors.

Uses:
- Adapter `disable_2fa(user, hard_reset=True)`
  - typically deletes `TOTPDevice` + `StaticDevice`
- Audit: `2FA_DISABLE`

### `device_list_view` (`/profile/<user_id>/devices/`)
Purpose:
- Show registered TOTP devices.

Uses:
- Adapter `list_devices(user)`

### `delete_device_view` (`/profile/<user_id>/devices/<device_id>/delete/`)
Purpose:
- Delete one device with last-device warning.

Uses:
- Adapter `delete_device(user, device_id)`
- Audit: `DEVICE_REMOVE`

### `global_2fa_settings_view` (`/profile/admin/settings/`)
Purpose:
- Admin global policy settings.

Uses:
- `GlobalTwoFactorSettingsForm`
- Audit: `ADMIN_OVERRIDE` for policy updates

### `user_2fa_status_view` (`/profile/admin/user-status/`)
Purpose:
- Admin table + per-user enable/disable action.

Uses:
- Profile flag updates: `UserProfile.two_fa_enforced`
- For disable action: adapter `disable_2fa(target_user, hard_reset=True)`
- For overview: adapter `is_2fa_enabled(user)`, `list_devices(user)`
- Audit: `ADMIN_OVERRIDE`

### `audit_log_view` (`/profile/admin/audit-log/`)
Purpose:
- Admin review of auth events.

Uses:
- `AuthenticationAuditLog.objects.all()[:100]`

---

## 3) Middleware Flow and Why It Matters

`auth_system/middleware.py` (`TwoFactorEnforcementMiddleware`) enforces policy consistently:
- checks if 2FA is required (`UserProfile` + global settings)
- checks device presence via `backend.is_2fa_enabled(user)`
- if device missing -> setup route
- if device exists but 2nd factor not yet verified -> `backend.begin_second_factor_challenge(...)`

This middleware is the core enforcement gate for all protected views.

---

## 4) `django-two-factor-auth` vs `django-otp` in This Project

## Common ground
Both are built on OTP concepts and can use:
- `TOTPDevice`
- `StaticDevice`
- `StaticToken`

So enrollment/disable/recovery model overlap is strong.

## Practical difference here

### `django-two-factor-auth`
- Adds full login/challenge workflow and verification state (`user.is_verified()`)
- Adds dedicated route namespace and pages (e.g. `two_factor:login`)
- Less custom code needed for challenge orchestration

In project terms:
- Backend class: `DjangoTwoFactorAuthBackend`
- Methods diverge mostly in auth challenge and verified-session semantics

### `django-otp`
- Lower-level primitives only; you own more challenge UX and orchestration
- More flexible for custom app-native flows
- Better when you want strict control over where/how verification happens

In project terms:
- Backend class: `DjangoOtpBackend`
- Shares model-level TOTP/static behavior, but challenge route/session policy is app-defined

---

## 5) 1-Page Decision Scorecard

Weights:
- Security: 30
- Complexity (lower is better): 20
- Maintainability: 20
- UX: 20
- Operations: 10

Scoring scale: 1-10, then weighted.

| Criterion | Weight | django-two-factor-auth | django-otp |
|---|---:|---:|---:|
| Security | 30 | 9 | 8 |
| Complexity | 20 | 8 | 6 |
| Maintainability | 20 | 8 | 8 |
| UX | 20 | 9 | 7 |
| Operations | 10 | 8 | 8 |
| **Weighted Total** | **100** | **85** | **75** |

## Score rationale (practical)
- `django-two-factor-auth` scores higher for fast, production-ready challenge UX and lower orchestration risk.
- `django-otp` scores lower on complexity/UX because you implement more flow pieces, but remains strong in maintainability if abstraction/tests are disciplined.

## Recommendation snapshot
- Choose `django-two-factor-auth` if you want quickest stable rollout with standard UX.
- Choose `django-otp` if you prioritize deep customization and owning the full challenge flow long-term.

---

## 6) Team Lead Shareable Summary

- We use `TOTPDevice` for TOTP device lifecycle, `StaticDevice`/`StaticToken` for single-use recovery codes.
- View logic is now adapter-driven; enforcement is middleware-driven.
- `django-two-factor-auth` and `django-otp` share model foundations, but differ in challenge/session orchestration.
- For our current goals (minimal, robust, testable), `django-two-factor-auth` is the lower-risk default; `django-otp` is the more flexible engineering platform.

