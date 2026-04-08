# TOTP Login Flow Implementation

## Overview
Fixed the login flow so that users with TOTP enabled are properly redirected to token verification after entering their credentials.

## Problem
When users tried to log in at `/accounts/login/`:
1. Django was using the default registration template which didn't exist (raised TemplateDoesNotExist)
2. Even with a template, users with TOTP enabled weren't being directed to the OTP challenge screen
3. The flow didn't distinguish between users with and without TOTP enabled

## Solution

### 1. **Created Custom Login View** (`auth_system/views.py`)
Added `custom_login_view()` that:
- Accepts username and password via Django's `AuthenticationForm`
- Checks if user has TOTP enabled via `TOTPDevice.objects.filter(user=user, confirmed=True)`
- **If TOTP enabled**: Stores user ID in session temporarily and redirects to OTP challenge page
- **If TOTP not enabled**: Logs user in directly and redirects to profile
- Logs all authentication attempts to audit log

### 2. **Enhanced OTP Challenge View** (`auth_system/views.py`)
Modified `otp_challenge_view()` to:
- Accept both fully authenticated users AND users in temporary auth state
- Get user from session if not yet fully authenticated
- After successful OTP verification, fully authenticate the user and clear temporary session keys
- Log successful login with audit trail

### 3. **Updated URL Configuration** (`drowning_sake/urls.py`)
- Imported `custom_login_view` from `auth_system.views`
- Added explicit route: `path('accounts/login/', custom_login_view, name='login')`
- This takes precedence over Django's default auth URLs

### 4. **Created Login Template** (`templates/registration/login.html`)
- Professional login form matching project styling
- Displays helpful message about 2FA
- Proper error handling for invalid credentials
- Matches the design of the OTP challenge template

## Login Flow Diagram

```
User visits /accounts/login/
    ↓
[Login Form - Username & Password]
    ↓
Valid Credentials?
    ├─ NO → Show validation errors
    └─ YES → Check for TOTP Device
            ├─ HAS TOTP → Store temp user ID in session
            │                ↓
            │           Redirect to /profile/otp-challenge/
            │                ↓
            │           [OTP Verification Form]
            │                ↓
            │           Valid OTP?
            │            ├─ NO → Show error, retry
            │            └─ YES → Verify OTP token
            │                     ↓
            │                Full authentication
            │                Clear temp session keys
            │                Redirect to profile
            │
            └─ NO TOTP → Direct login (auth_login)
                            ↓
                        Redirect to profile
```

## Session Management
- **Temporary Auth State**: Uses `_temp_auth_user_id` and `_temp_auth_backend` session keys
- **OTP Verification**: Uses `otp_verified` session key
- **Cleanup**: Temporary keys are deleted after successful OTP verification

## Audit Logging
All login events are logged:
- `LOGIN_ATTEMPT`: Username/password verification passed
- `LOGIN_SUCCESS`: OTP verified or direct login completed
- `LOGIN_FAILED`: Authentication failed

## Testing
All 20 existing tests pass, including:
- Index redirect tests
- Profile access tests
- TOTP flow tests
- 2FA enforcement middleware tests
- Admin views tests

## User Experience
1. User enters username and password
2. System checks for TOTP
3. **If TOTP enabled**: User sees friendly message and is directed to OTP form
4. **If TOTP not enabled**: User is logged in immediately
5. All with proper error handling and audit trails

## Security Features
- Session-based temporary authentication prevents full login until OTP verified
- All attempts are logged for audit trail
- Supports both TOTP tokens and backup static tokens
- Prevents account enumeration through consistent error messages

