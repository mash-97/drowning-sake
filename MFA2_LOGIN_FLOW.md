# MFA2 Login Flow Implementation (django-mfa2 Plugin)

## Overview
Fixed the login flow for the `plugin/django-mfa2` branch to properly integrate with the django-mfa2 plugin and handle multi-factor authentication verification.

## Problem on MFA2 Branch
1. No login template - resulted in `TemplateDoesNotExist` error at `/accounts/login/`
2. No integration between login form and MFA2 plugin verification
3. Users with MFA enabled weren't being directed to verification properly
4. Missing proper audit logging for login attempts

## Solution

### 1. **Custom Login View** (`auth_system/views.py`)
Added `custom_login_view()` that:
- Uses Django's `AuthenticationForm` for secure username/password validation
- Checks if user has MFA enabled using `User_Keys.objects.filter(username=user.username, key_type='TOTP', enabled=True)`
- **If MFA enabled**: 
  - Logs user in with `auth_login()`
  - Sets `mfa_next` session variable with redirect URL
  - Calls `mfa_verify(request, user.username)` from mfa plugin
  - Returns the MFA verification response
- **If MFA not enabled**: 
  - Direct login with redirect to profile
- Logs all authentication attempts to audit trail

### 2. **Login Template** (`templates/registration/login.html`)
- Professional login form matching project styling
- Displays helpful message about MFA
- Proper error handling for invalid credentials
- Compatible with Django's `AuthenticationForm` rendering
- CSRF protection enabled

### 3. **Updated URL Configuration** (`drowning_sake/urls.py`)
```python
path('accounts/login/', custom_login_view, name='login'),
```
- Placed BEFORE default auth URLs to take precedence
- Imports `custom_login_view` from `auth_system.views`

## MFA2 Plugin Integration
The django-mfa2 plugin provides:
- `User_Keys` model for storing MFA credentials (TOTP, U2F, Email, etc.)
- `mfa_verify()` view that handles MFA verification UI and logic
- `is_mfa()` helper to check if user has completed MFA verification
- Support for multiple MFA methods (TOTP, U2F, Email, Recovery codes)

## Login Flow for MFA2

```
User visits /accounts/login/
    ↓
[Login Form - Username & Password]
    ↓
Form validated?
    ├─ NO → Show validation errors
    └─ YES → Authenticate user
            (auth_login called)
            ↓
        Check for User_Keys with type='TOTP' and enabled=True
            ├─ HAS MFA → Set session['mfa_next'] = redirect_url
            │            ↓
            │        Call mfa_verify(request, username)
            │            ↓
            │        MFA Plugin handles:
            │        - Select MFA method
            │        - Verify code/token
            │        - Setup trusted device
            │            ↓
            │        Redirect to profile on success
            │
            └─ NO MFA → Redirect to profile immediately
```

## Session Management
- **`mfa_next`**: Stores the redirect URL after MFA verification completes
- Used by middleware to redirect to intended destination after successful MFA

## Audit Logging
All authentication events are logged:
- `LOGIN_ATTEMPT`: Username/password verification passed
- `REDIRECTED_TO_MFA`: User directed to MFA verification
- `LOGIN_SUCCESS`: Direct login completed (no MFA required)
- `LOGIN_FAILED`: Authentication failed

## MFA2 Models Used
```python
User_Keys.objects.filter(
    username=user.username,
    key_type='TOTP',          # Could be 'TOTP', 'U2F', 'Email', 'Recovery'
    enabled=True
)
```

## Comparison: MFA2 vs OTP Branch

| Aspect | MFA2 Branch | OTP Branch |
|--------|-----------|-----------|
| **Library** | django-mfa2 | django-otp |
| **Model** | User_Keys | TOTPDevice |
| **Verification** | mfa_verify() view | otp_challenge_view() |
| **Methods** | Multi-method (TOTP, U2F, Email) | TOTP only |
| **Temp Auth** | Full login, then MFA | Temp auth till OTP verified |
| **Recovery** | Via MFA plugin | StaticDevice/backup tokens |

## Files Modified on MFA2 Branch

| File | Change | Purpose |
|------|--------|---------|
| `auth_system/views.py` | Added `custom_login_view()` | Handles login with MFA detection |
| `drowning_sake/urls.py` | Added custom login route | Routes `/accounts/login/` to custom view |
| `templates/registration/login.html` | Created new template | Professional login form UI |

## Key Differences from OTP Branch

### MFA2 Approach:
1. User authenticates immediately on login form
2. After auth, middleware/verify handles MFA separately
3. MFA plugin has its own verification interface

### OTP Approach:
1. User enters credentials
2. If TOTP enabled, temp auth state stored
3. Custom OTP challenge page shown before full login

## Testing

### Test Case 1: User WITHOUT MFA
```
1. Visit /accounts/login/
2. Enter username/password
3. Should see: Logged in, redirected to profile
4. Status: ✅ Direct login
```

### Test Case 2: User WITH MFA (TOTP)
```
1. Visit /accounts/login/
2. Enter username/password (correct)
3. Should see: Redirected to MFA plugin's verification page
4. Select TOTP method or enter code if pre-selected
5. Enter authenticator code
6. Should see: Logged in, redirected to profile
7. Status: ✅ MFA verification flow
```

### Test Case 3: Invalid Credentials
```
1. Visit /accounts/login/
2. Enter username/wrong password
3. Should see: Error message on login form
4. Status: ✅ Proper error handling
```

## Configuration in Settings

The middleware in `auth_system/middleware.py` handles the flow:
```python
if not is_mfa(request):
    request.session["mfa_next"] = request.get_full_path()
    response = mfa_verify(request, user.username)
```

The middleware calls `is_mfa()` to check if user completed MFA verification.

## Security Features
- ✅ CSRF protection on login form
- ✅ Proper authentication via Django's auth system
- ✅ MFA plugin handles secure token verification
- ✅ Session-based state management
- ✅ All attempts logged to audit trail
- ✅ Support for multiple MFA methods

## Troubleshooting

### Issue: "TemplateDoesNotExist: registration/login.html"
**Solution**: Ensure templates/registration/login.html exists and TEMPLATES setting includes 'DIRS': [BASE_DIR / 'templates']

### Issue: MFA not being triggered after login
**Solution**: Check that:
1. User has User_Keys with key_type='TOTP' and enabled=True
2. Middleware is in MIDDLEWARE list
3. Global 2FA settings are configured

### Issue: Redirect loop between login and MFA
**Solution**: Check that `/mfa/` path is exempt in middleware's `_is_exempt_path()`

## Next Steps
To further improve the login flow, consider:
- Add "Remember this device" option via trusted_devices
- Add password reset functionality
- Implement rate limiting on login attempts
- Add social authentication (OAuth2)

