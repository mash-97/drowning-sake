# Quick Start Guide - TOTP Login System

## Installation & Setup

### Prerequisites
- Python 3.12+
- Django 6.0.3
- Virtual environment activated

### 1. Install Required Packages
```bash
pip install qrcode pillow
```

### 2. Database Migrations (Already Done)
```bash
python manage.py migrate
```

### 3. Create Superuser (for Django admin)
```bash
python manage.py createsuperuser
```

### 4. Create Test Users (Optional)
```bash
python manage.py shell
>>> from django.contrib.auth.models import User
>>> from auth_system.models import UserProfile
>>> user = User.objects.create_user('testuser', 'test@example.com', 'password123')
>>> UserProfile.objects.create(user=user)
>>> exit()
```

---

## Running the Server

```bash
python manage.py runserver
```

Access at: `http://localhost:8000`

---

## Automated Test Run

Use these commands to validate the implementation quickly:

```bash
python manage.py check
python manage.py test -v 2
```

Run only auth-related tests:

```bash
python manage.py test auth_system -v 2
```

See `TESTING_GUIDELINES.md` for coverage details and extension patterns.
For plugin comparison runs, see `TEST_MATRIX.md`.

Generate assessment reports from matrix status data:

```bash
python manage.py generate_assessment_reports
```

View generated reports in browser (staff-only):
- `/assessments/`

---

## Testing the TOTP Flow

### Test Users
- **Regular User:** username: `testuser`, password: (set by you)
- **Admin User:** username: `admin`, password: (set by you)

### Test Scenario 1: Enable 2FA
1. Log in as testuser at `/two-factor/login/`
2. Navigate to `/profile/` (or click Profile in header)
3. Click "2FA Settings" tab
4. Click "Enable 2FA"
5. Scan QR code with authenticator app (Google Authenticator, Authy, etc.)
6. Enter 6-digit code from app
7. Save backup codes

### Test Scenario 2: Login with TOTP
1. Log out
2. Try to log in with username/password
3. System prompts for TOTP code from authenticator app
4. Enter code → Access granted

### Test Scenario 3: Edit Profile
1. Log in and go to `/profile/`
2. Click "Edit Profile"
3. Update name, email, phone, avatar, bio
4. Save changes

### Test Scenario 4: Admin Settings (Admin Only)
1. Log in as admin
2. Navigate to `/profile/admin/settings/`
3. Configure global 2FA policies
4. View `/profile/admin/user-status/` for user 2FA overview
5. View `/profile/admin/audit-log/` for authentication audit trail

---

## Key Endpoints

### Profile Management
- `/profile/` - View own profile
- `/profile/<user_id>/` - View specific user profile (admin only for others)
- `/profile/<user_id>/edit/` - Edit profile
- `/profile/<user_id>/settings/` - TOTP settings

### TOTP Setup & Management
- `/profile/<user_id>/setup-totp/` - Enable TOTP
- `/profile/<user_id>/show-backup-codes/` - View backup codes
- `/profile/<user_id>/disable-totp/` - Disable TOTP
- `/profile/<user_id>/devices/` - Manage devices
- `/profile/<user_id>/devices/<device_id>/delete/` - Delete device

### Admin Functions
- `/profile/admin/settings/` - Global 2FA configuration
- `/profile/admin/user-status/` - User 2FA status overview
- `/profile/admin/audit-log/` - Authentication audit log
- `/assessments/` - Plugin assessment report list (staff only)

### Legacy (django-two-factor)
- `/two-factor/login/` - Login with 2FA
- `/two-factor/backup/` - Enter backup code

### Canonical Auth Entry (all backends)
- `/auth/login/` - Backend-aware login entry (`two_factor`, `otp`, or `mfa2` selected by `TWO_FA_PLUGIN`)
- Backend-specific challenge routes:
  - `two_factor_auth`: `/two-factor/...`
  - `mfa2`: `/mfa/...`

---

## Database Models Overview

### UserProfile
Stores extended user information including:
- Phone number, avatar, bio
- TOTP verification status
- Last TOTP setup timestamp

### GlobalTwoFactorSettings
Singleton model for admin-controlled policies:
- Global 2FA enforcement
- Grace period for new users
- Device limits per user
- Session timeout

### AuthenticationAuditLog
Logs all authentication events:
- Login/logout, 2FA setup/disable
- Failed attempts, device changes
- IP address, user agent, timestamp

---

## File Locations

**App Code:** `/home/mrahman/tests/django-tests/drowning_sake/auth_system/`
- `models.py` - Database models
- `views.py` - View functions
- `forms.py` - Django forms
- `urls.py` - URL routing
- `admin.py` - Django admin config

**Templates:** `/home/mrahman/tests/django-tests/drowning_sake/templates/`
- `base.html` - Base template
- `profile/` - Profile pages
- `admin/` - Admin pages

**Documentation:** `/home/mrahman/tests/django-tests/drowning_sake/`
- `PROJECT_SPECIFICATION.md` - Detailed spec
- `IMPLEMENTATION_SUMMARY.md` - Implementation details
- `TESTING_GUIDELINES.md` - Test execution and extension guide
- `TEST_MATRIX.md` - Multi-plugin command matrix and report format
- `PLUGIN_EVALUATION_SPEC.md` - Minimum-scope plugin evaluation spec

---

## Testing Checklist

- [ ] Create user account
- [ ] Log in without 2FA
- [ ] Enable 2FA (scan QR code)
- [ ] Save backup codes
- [ ] Log out and log in with TOTP
- [ ] View and edit profile
- [ ] Disable 2FA
- [ ] Test device management
- [ ] Admin: view user 2FA status
- [ ] Admin: view audit logs
- [ ] Admin: configure global settings

---

## Troubleshooting

### "TOTP code didn't verify"
- Check authenticator app time is synced
- Ensure you're entering current 6-digit code
- Try ±1 time window codes

### "Template not found"
- Ensure templates are in correct directory
- Check template path in view render() calls
- Run `python manage.py check`

### "User can't access admin functions"
- Ensure user has `is_staff=True`
- Check permission decorators in views
- Verify audit logs

### "No backup codes displayed"
- Codes only shown once after setup
- Check `request.session['backup_codes']`
- Regenerate from admin interface

---

## Minimal Classic Design Notes

The UI follows these principles:
- No external CSS frameworks
- Inline CSS for simplicity
- Neutral color palette (grays, whites, single accent color)
- Clear typography hierarchy
- Generous whitespace
- Simple, obvious call-to-actions
- Mobile-responsive grid layout

---

## Security Best Practices

1. **Use HTTPS in production** - Django settings: `SECURE_SSL_REDIRECT = True`
2. **Rate limiting** - Implement on login attempts (future enhancement)
3. **Session timeout** - Already configured (30 min default)
4. **Audit logging** - All auth events logged automatically
5. **CSRF protection** - Enabled on all forms
6. **Backup codes** - Store securely, shown only once

---

## Next Steps for Development

1. **Phase 2:** Add avatar upload, device rename, backup code regeneration
2. **Phase 3:** Enhanced admin dashboards, batch operations
3. **Phase 4:** Rate limiting, session management, anomaly detection

See `PROJECT_SPECIFICATION.md` for detailed feature roadmap.

---

## Support

For detailed information, see:
- `PROJECT_SPECIFICATION.md` - Complete spec and design
- `IMPLEMENTATION_SUMMARY.md` - Implementation details
- Django OTP docs: https://django-otp.readthedocs.io/
- Django Two-Factor docs: https://django-two-factor.readthedocs.io/

---

**Version:** 1.0.0  
**Status:** Ready for Testing  
**Last Updated:** April 2, 2026


