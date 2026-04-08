# 2FA Branch Comparison Report

Base branch: `test/build-from-project-spec`  
Comparison branches:
- `plugin/django-otp`
- `plugin/django-mfa2`

## 1. Purpose

Compare two sibling implementations that preserve the same user-facing workflow while swapping the underlying authentication plugin stack.

### Core workflow to keep identical
- Profile page and settings layout
- Admin per-user enable/disable behavior
- Global 2FA settings
- Audit logging
- Minimal classic UI
- Same high-level login/setup/disable/recovery intent

## 2. What has been implemented

### Base branch: `test/build-from-project-spec`
- Current working reference implementation.
- Uses `django-two-factor-auth`-style flow.
- Baseline test suite passed before branching.

### Branch: `plugin/django-otp`
Latest commit: `67d530e` — `otp branch: add native OTP challenge verification flow`

Implemented:
- Switched login entry to Django auth login route.
- Kept `django-otp` as the OTP engine.
- Added native OTP challenge route: `/profile/otp-challenge/`.
- Added challenge view/template.
- Middleware now redirects users with a configured device to OTP challenge when not verified.
- Tests cover OTP challenge verification and redirect behavior.

### Branch: `plugin/django-mfa2`
Latest commit: `3cd6caf` — `mfa2 branch: implement native mfa key and challenge flows`

Implemented:
- Added `mfa` app integration and required MFA settings.
- Added `/mfa/` route inclusion.
- Reworked setup / verify / disable / device / recovery flows to use `mfa.models.User_Keys`.
- Middleware uses `mfa.helpers.is_mfa` and `mfa.views.verify` style challenge flow.
- Tests cover `mfa` key creation, recovery code generation, native challenge redirect, and revocation behavior.

## 3. Branch checklist status

### Shared checklist status
- [x] Baseline branch verified
- [x] Branches created from the same base commit
- [x] Baseline test suite run before splitting
- [x] Shared workflow kept as the comparison target

### `plugin/django-otp` checklist
- [x] Keep shared profile/admin workflow stable
- [x] Use `django-otp` as the OTP engine
- [x] Preserve login/navigation consistency
- [x] Add OTP-specific challenge view
- [x] Run `manage.py check`
- [x] Run `auth_system` tests

### `plugin/django-mfa2` checklist
- [x] Add `mfa` app and settings
- [x] Use native `mfa` key/session flow
- [x] Preserve shared profile/admin workflow
- [x] Add MFA-native challenge behavior
- [x] Run `manage.py check`
- [x] Run `auth_system` tests

## 4. Test evidence

### Base branch evidence
- `python -u manage.py test auth_system -v 2`
- Result: **18 tests passed**

### `plugin/django-otp` evidence
- `python -u manage.py check` → PASS
- `python -u manage.py test auth_system -v 2` → PASS
- Result: **20 tests passed** after OTP challenge flow updates

### `plugin/django-mfa2` evidence
- `python -u manage.py check` → PASS
- `python -u manage.py test auth_system -v 2` → PASS
- Result: **20 tests passed** after MFA-native flow updates

## 5. Comparison summary

| Area | Base (`two_factor` workflow) | `plugin/django-otp` | `plugin/django-mfa2` |
|---|---|---|---|
| Login entry | `two_factor:login` baseline | Django auth login with OTP challenge | Django auth login with MFA challenge |
| Workflow complexity | Moderate | Lower / clearer | Higher / broader |
| Native device model | OTP/TOTP devices | OTP/TOTP devices | `mfa.User_Keys` |
| Recovery flow | Backup codes | Backup codes + OTP challenge | Recovery keys / MFA-native handling |
| Admin disable/reset | Supported | Supported | Supported |
| Best for | Current baseline | Clean OTP-centric branch | Broader MFA-centric branch |

## 6. Key differences and caveats

### `plugin/django-otp`
Pros:
- Closest to your current workflow.
- Easier to keep classic TOTP-only behavior.
- Strong fit if you want a clean OTP engine with your own UI.

Cons:
- Still OTP-centric; not a full MFA product.
- Requires your app to own the challenge UI and some recovery UX.

### `plugin/django-mfa2`
Pros:
- Better fit if you want broader MFA methods later.
- Native `mfa` model/session behavior is available for richer flows.
- More aligned with email/trusted-device/FIDO-style expansion.

Cons:
- More opinionated and more integration-sensitive.
- URLs and challenge flow are more specialized.
- Native MFA semantics are more complex than a simple TOTP-only design.

## 7. Current recommendation

If your immediate goal is:
- **same workflow, least disruption, strong TOTP focus** → `plugin/django-otp`
- **same workflow, broader MFA future, more plugin-native flexibility** → `plugin/django-mfa2`

### Practical choice
- Use `plugin/django-otp` as the simpler, cleaner operational branch.
- Use `plugin/django-mfa2` as the broader future-facing branch.

## 8. Next validation steps

For both branches, keep comparing with the same commands:
```bash
python manage.py check
python manage.py test auth_system -v 2
```

Optional broader run:
```bash
python manage.py test -v 2
```

Then compare:
- login/challenge UX
- device/recovery flow
- admin disable/reset ease
- code complexity
- maintenance cost

## 9. Final note

The comparison is fair only if both branches preserve the same profile/admin workflow and differ mainly in the plugin wiring and native challenge/recovery mechanics.

