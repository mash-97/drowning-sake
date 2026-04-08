# Testing Guidelines

This document describes how to run and extend tests for the TOTP/profile system.

## Scope

Current automated coverage focuses on:
- Profile access permissions
- Admin-only views and settings updates
- Core TOTP setup flow behavior
- Backup code session behavior
- TOTP disable cleanup behavior

Main test module:
- `auth_system/tests.py`

## Run Checks and Tests

Run from the project root (`/home/mrahman/tests/django-tests/drowning_sake`).

```bash
python manage.py check
python manage.py test -v 2
```

Run only auth system tests:

```bash
python manage.py test auth_system -v 2
```

Run one specific test case:

```bash
python manage.py test auth_system.tests.TotpFlowTests -v 2
```

## What The Tests Validate

- `ProfileAccessTests`
  - Login is required for profile routes.
  - A user can access only their own profile.
  - Admin users can access other users' profiles.
  - A profile record is created automatically.

- `AdminViewsTests`
  - Non-admin users are blocked from admin settings.
  - Admin users can load settings.
  - Admin users can submit and persist settings changes.

- `TotpFlowTests`
  - TOTP setup GET creates an unconfirmed `TOTPDevice`.
  - TOTP setup POST confirms device and generates 10 backup codes.
  - Backup codes in session are one-time display.
  - Disabling TOTP removes OTP devices and resets profile state.

## Patterns For Adding New Tests

1. Use Django `TestCase` and `self.client`.
2. Create users in `setUp()` with stable usernames/passwords.
3. Use `reverse()` for all route assertions.
4. Prefer behavior assertions (status codes, redirects, DB state) over fragile HTML text checks.
5. Mock external/volatile behavior when needed (example: TOTP token validation).

## Common Failure Triage

- `NoReverseMatch`
  - Check route names in `auth_system/urls.py` and template `{% url %}` tags.
- Unexpected redirects
  - Confirm login state and `is_staff` role in tests.
- TOTP setup POST failures
  - Ensure default device exists before posting token.
- Template render failures in tests
  - Validate base navigation links reference valid URL names.

## Recommended CI Baseline

Use this minimal command set in CI:

```bash
python manage.py check
python manage.py test -v 2
```

This catches configuration issues and auth/TOTP regressions early.

## Plugin Matrix Draft

For planned multi-plugin comparison (`TWO_FA_PLUGIN`), use:
- `TEST_MATRIX.md` for exact command matrix and report template
- `docker-compose.test-matrix.yml` for containerized matrix runs
- `requirements-test.txt` for pinned test/dependency installation in matrix runs

Current note: adapter scaffolding exists, runtime plugin switching is not wired yet.

