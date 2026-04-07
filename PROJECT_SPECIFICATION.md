# TOTP Login System with Profile Management - Project Specification

**Project**: drowning_sake  
**Version**: 1.0.0  
**Status**: Specification Phase  
**Date**: April 2, 2026

---

## 1. Executive Summary

This document outlines the specification for a minimal, classically-designed TOTP (Time-based One-Time Password) login system integrated with Django's authentication framework. The system provides two user types (Normal Users and Admin Users) with a shared profile page containing basic information management and two-factor authentication settings. Admin users have additional access to global two-factor configuration.

**Key Goals:**
- Minimal, classic UI aesthetic
- Simplified TOTP enablement flow
- Unified profile page for both user types
- Admin-controlled global 2FA settings
- Leverages existing `django-otp` and `django-two-factor` packages

---

## 2. System Architecture Overview

### 2.1 High-Level Components

```
┌─────────────────────────────────────────────────────────────┐
│                   Django Application                         │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Authentication Layer                                 │   │
│  │  - django-otp (Core OTP Management)                  │   │
│  │  - django-two-factor (UI & Workflows)                │   │
│  │  - Custom Extended Views                             │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Profile Management Layer                             │   │
│  │  - User Profile View (Basic Info)                    │   │
│  │  - Profile Edit View                                 │   │
│  │  - TOTP Settings View                                │   │
│  │  - Device Management View                            │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Admin Management Layer                               │   │
│  │  - Global 2FA Settings View                          │   │
│  │  - User 2FA Status Overview                          │   │
│  │  - Enforcement Rules Management                      │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ Middleware Layer                                     │   │
│  │  - OTPMiddleware (from django-otp)                   │   │
│  │  - Session Management                               │   │
│  │  - CSRF Protection                                   │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Framework | Django 6.0.3 | Web framework |
| OTP Library | django-otp | Core TOTP/OTP management |
| 2FA UI | django-two-factor | Pre-built 2FA workflows |
| Database | SQLite (dev) / PostgreSQL (prod) | Data persistence |
| Authentication | Django Auth + OTP | User authentication |
| Templating | Django Templates | Minimal classic UI |

---

## 3. User Types & Roles

### 3.1 Normal User
- **Permissions:**
  - Access own profile page
  - View/edit basic personal information (email, name, etc.)
  - Enable/disable TOTP
  - Manage personal TOTP devices
  - Generate/regenerate backup codes
  - View recovery options

- **Restrictions:**
  - Cannot access other users' profiles
  - Cannot access admin settings
  - Cannot access global 2FA configuration

### 3.2 Admin User
- **Permissions:**
  - All Normal User permissions
  - Access global 2FA settings (admin-only sector)
  - Configure global 2FA enforcement policies
  - View aggregate user 2FA status
  - Override user 2FA settings (if needed)
  - Access admin dashboard for 2FA statistics

- **Restrictions:**
  - Same profile restrictions as normal users for their own profile

---

## 4. Data Models & Database Schema

### 4.1 Extended User Profile

```
UserProfile (Custom Model)
├── user (ForeignKey → User) [PrimaryKey]
├── phone_number (CharField, optional)
├── avatar (ImageField, optional)
├── bio (TextField, optional)
├── two_fa_enforced (BooleanField, default=False)
├── last_totp_setup (DateTimeField, nullable)
├── totp_verified (BooleanField, default=False)
└── created_at (DateTimeField, auto_now_add=True)
    └── updated_at (DateTimeField, auto_now=True)
```

### 4.2 TOTP Device Management

**Leveraged from `django-otp.plugins.otp_totp`:**
- `StaticDevice` - Static tokens (backup codes)
- `TOTPDevice` - TOTP devices
- Existing OTP models automatically manage device state

### 4.3 Global 2FA Settings

```
GlobalTwoFactorSettings (Admin Model)
├── enforce_2fa_globally (BooleanField, default=False)
├── grace_period_days (IntegerField, default=0)
├── allow_backup_codes (BooleanField, default=True)
├── allow_multiple_devices (BooleanField, default=True)
├── max_devices_per_user (IntegerField, default=5)
├── require_totp_on_admin (BooleanField, default=True)
├── session_timeout_minutes (IntegerField, default=30)
├── allow_recovery_codes (BooleanField, default=True)
├── created_at (DateTimeField, auto_now_add=True)
└── updated_at (DateTimeField, auto_now=True)
```

### 4.4 Audit Log

```
AuthenticationAuditLog (Model)
├── user (ForeignKey → User, nullable)
├── event_type (CharField, choices=[LOGIN, LOGOUT, 2FA_SETUP, DEVICE_ADD, etc.])
├── ip_address (GenericIPAddressField)
├── user_agent (CharField)
├── success (BooleanField)
├── details (JSONField, nullable)
├── timestamp (DateTimeField, auto_now_add=True)
└── session_id (CharField, nullable)
```

---

## 5. User Flow Diagrams

### 5.1 Initial Login & TOTP Setup Flow

```
User Access App
    ↓
[Authentication Required]
    ├─→ User logs in with username/password
    ├─→ Password verified by Django Auth
    ├─→ Check if 2FA is required/enabled
    │
    ├─[2FA Disabled]→ User proceeds to dashboard
    │
    └─[2FA Enabled/Required]
        ├─→ Verify TOTP token
        ├─→ Success: Create OTP session
        ├─→ Redirect to Profile/Dashboard
        └─→ Failure: Re-prompt for TOTP or backup code
```

### 5.2 Profile Page Access Flow

```
Authenticated User
    ↓
[Access /profile/]
    ├─→ Check if user is authenticated (OTP verified if 2FA enabled)
    ├─→ Check permissions (own profile or admin override)
    ├─→ Render Profile Page with tabs:
    │
    ├─ [Basic Information Tab]
    │  ├─→ Display: Name, Email, Phone, Avatar, Bio
    │  └─→ Edit button → Form view
    │
    └─ [Settings Tab]
       ├─→ Display: TOTP status, Devices, Backup codes
       ├─→ Enable/Disable TOTP
       ├─→ Manage Devices
       ├─→ Regenerate Backup Codes
       │
       └─[Admin User Only]
          └─→ Global 2FA Settings sector
```

### 5.3 TOTP Enablement Flow

```
User clicks "Enable TOTP"
    ↓
[Generate QR Code]
    ├─→ Backend generates TOTP secret
    ├─→ QR code generated for authenticator app
    ├─→ Display QR + Secret key (for manual entry)
    ├─→ Show list of recommended authenticator apps
    │
[User scans QR code]
    ├─→ User scans with authenticator app
    ├─→ Returns to form with TOTP token
    │
[Verify Token]
    ├─→ Success: Confirm TOTP enabled
    ├─→ Generate backup codes
    ├─→ Show backup codes (one-time display)
    ├─→ User acknowledges (stored, understood)
    └─→ Redirect to profile with success message
```

---

## 6. URL Structure & Routing

### 6.1 Base Routes

```
/two-factor/                          # Inherited from django-two-factor
├── login/                            # Login page (extended or default)
├── backup/                           # Backup token input
├── setup/                            # Setup wizard
└── profile/                          # Extended profile page

/profile/                             # Custom profile routes
├── <int:user_id>/                   # View user profile
│   ├── edit/                         # Edit profile info
│   ├── settings/                     # TOTP/2FA settings
│   ├── devices/                      # Manage devices
│   │   ├── add/                      # Add new device
│   │   ├── <int:device_id>/delete/   # Delete device
│   │   └── <int:device_id>/rename/   # Rename device
│   ├── backup-codes/                 # Backup code management
│   │   ├── view/                     # View existing codes
│   │   └── regenerate/               # Regenerate codes
│   └── recovery/                     # Recovery options
│
├── admin/                            # Admin-only routes
│   ├── settings/                     # Global 2FA settings
│   ├── users/                        # User 2FA status overview
│   └── audit-log/                    # Authentication audit log
```

---

## 7. View Layer Organization

### 7.1 Authentication Views (Extends django-two-factor)

| View | Purpose | User Type |
|------|---------|-----------|
| `TOTPLoginView` | TOTP token entry during login | All Users |
| `BackupTokenView` | Backup code entry if TOTP fails | All Users |
| `SetupTOTPView` | Initial TOTP setup workflow | All Users |

### 7.2 Profile Views (Custom)

| View | Purpose | User Type |
|------|---------|-----------|
| `ProfileView` | Display profile with tabs (Basic + Settings) | All Users |
| `ProfileEditView` | Edit basic user information | All Users |
| `TOTPSettingsView` | TOTP enable/disable + status | All Users |
| `DeviceManagementView` | List, add, delete, rename TOTP devices | All Users |
| `BackupCodeView` | Display & regenerate backup codes | All Users |
| `RecoveryMethodView` | Manage recovery options | All Users |

### 7.3 Admin Views (Custom)

| View | Purpose | User Type |
|------|---------|-----------|
| `GlobalTwoFactorSettingsView` | Configure global 2FA policies | Admin Only |
| `UserTwoFactorStatusView` | Overview of all users' 2FA status | Admin Only |
| `AuditLogView` | View authentication audit logs | Admin Only |

---

## 8. Template Structure

### 8.1 Template Hierarchy (Minimal Classic Design)

```
templates/
├── base.html
│   ├── Header (Logo, Nav, User Menu)
│   ├── Main content area
│   ├── Footer
│   └── Messages/Alerts section
│
├── auth/
│   ├── login.html                  # Custom login (extends two_factor login)
│   ├── totp_verify.html            # TOTP token entry
│   ├── backup_token.html           # Backup code entry
│   └── setup_totp.html             # TOTP setup with QR code
│
├── profile/
│   ├── profile_base.html           # Tab layout + navigation
│   ├── tabs/
│   │   ├── basic_info.html         # Display basic info with edit button
│   │   ├── basic_info_edit.html    # Edit form
│   │   └── settings.html           # TOTP settings tab (see below)
│   │
│   └── settings/
│       ├── totp_status.html        # Enable/disable TOTP section
│       ├── device_list.html        # List devices
│       ├── add_device.html         # Add new device form
│       ├── backup_codes.html       # Backup codes display/regenerate
│       └── recovery.html           # Recovery methods
│
├── admin/
│   ├── global_settings.html        # Global 2FA configuration
│   ├── user_status.html            # User 2FA status table
│   └── audit_log.html              # Audit log table
│
└── components/
    ├── form_field.html             # Reusable form field
    ├── alert.html                  # Alert/message component
    ├── device_card.html            # Device display card
    ├── tab_navigation.html         # Tab switcher
    └── qr_code.html                # QR code display
```

### 8.2 Design Principles (Minimal Classic)

- **Color Palette**: Neutral grays, whites, single accent color (e.g., dark blue)
- **Typography**: System fonts (sans-serif), clear hierarchy
- **Spacing**: Generous whitespace, aligned grid
- **Forms**: Simple labels, clear inputs, obvious CTAs
- **Icons**: Optional, minimal line-based icons only
- **Responsive**: Mobile-first, single-column layout

---

## 9. Permission & Authorization Logic

### 9.1 Authentication Decorators/Mixins

```python
@login_required                    # Ensure user is authenticated
@otp_required                      # Ensure OTP verified (if 2FA enabled)
@admin_required                    # Ensure user is admin
@permission_required               # Generic permission check
```

### 9.2 Permission Checks

| Scenario | Check | Action |
|----------|-------|--------|
| User accesses own profile | `request.user == profile_user` or `is_staff` | Allow |
| User accesses other's profile | `request.user != profile_user` and not `is_staff` | Deny (403) |
| User accesses admin settings | `request.user.is_staff` | Allow; otherwise deny (403) |
| User performs TOTP action | `request.user == target_user` or `is_staff` | Allow |
| User views audit log | `request.user.is_staff` | Allow; otherwise deny (403) |
| Admin toggles a user's 2FA enforcement | `request.user.is_staff` | Allow; otherwise deny (403) |

### 9.3 OTP Requirement Logic

- **Default**: OTP required for all users if globally enabled
- **Grace Period**: Allow N days after account creation before enforcing 2FA
- **Admin Override**: Staff users can bypass 2FA for testing/admin access (audit logged)

---

## 10. Feature Breakdown & Requirements

### 10.1 Core Authentication Features

**Feature: TOTP Enablement**
- User initiates TOTP setup from profile settings
- System generates TOTP secret key
- QR code displayed for authenticator app
- Secret key available for manual entry
- User scans/enters in authenticator app
- User verifies token to confirm setup
- Backup codes generated and stored
- TOTP status updated in user profile

**Feature: TOTP Verification**
- During login, after password auth, prompt for TOTP token
- User enters 6-digit code from authenticator app
- Verify token against user's TOTP device
- On success: Create OTP session, allow login
- On failure: Show error, allow backup code attempt
- Rate limit attempts (e.g., max 3 attempts per 5 minutes)

**Feature: Backup Codes**
- Generated during TOTP setup (e.g., 10 codes)
- Single-use tokens
- User can view codes during setup (only time displayed in full)
- User can regenerate codes (invalidates all previous codes)
- Display as downloadable text file or printable format
- Use one code during login if TOTP unavailable

### 10.2 Profile Management Features

**Feature: Basic Information Display & Edit**
- Display: Name, Email, Phone, Avatar, Bio, Account Created Date
- Edit: Allow user to update name, email, phone, avatar, bio
- Validation: Email uniqueness, phone format, file size for avatar
- Success message after save
- Preserve state if validation fails

**Feature: Device Management**
- List all registered TOTP devices
- Display: Device name, last used date, added date
- Add device: Initiate TOTP setup for additional device (if allowed)
- Delete device: Remove registered device (with confirmation)
- Rename device: Change device name (for user organization)
- Limit: Enforce max devices per user (from global settings)

**Feature: Backup Code Management**
- View generated backup codes status (count, dates)
- Regenerate codes: Invalidate all, generate new set
- Confirmation dialog before regenerating
- Download/print backup codes
- Visual indicator of how many codes used/remaining

**Feature: Recovery Methods**
- Email recovery: Option to receive codes via email
- Alternative contact: Secondary email or phone
- Account recovery process (if user loses all devices/codes)

### 10.3 Admin Features

**Feature: Global 2FA Settings**
- Toggle: Enforce 2FA globally for all users
- Grace period: Days before enforcement applies
- Device limits: Max devices per user
- Backup codes: Allow/disallow
- Multiple devices: Allow/disallow
- Session timeout: Inactivity timeout (in minutes)
- Admin enforcement: Require 2FA for staff users

**Feature: User 2FA Status Overview**
- Table: User, 2FA enabled, devices count, last login, status
- Filter: By 2FA status, by role, by department
- Export: Download user 2FA report
- Quick actions: Enable 2FA for user, disable 2FA for user, reset device, contact user
- Action endpoint: submit POST actions from `UserTwoFactorStatusView` (`/profile/admin/user-status/`) to avoid extra admin screens
- Enable behavior: set `UserProfile.two_fa_enforced=True`; if user has no confirmed `TOTPDevice`, redirect user to setup/enforcement flow on next protected request
- Disable behavior: set `UserProfile.two_fa_enforced=False`; optionally revoke all user `TOTPDevice` and `StaticDevice` entries (policy-controlled hard disable)
- Safety rules: actions are idempotent and must return clear success/warning messages when no state change is required

**Feature: Audit Log**
- Events logged: Login, logout, 2FA setup, device add/remove, failed attempts
- Columns: Timestamp, user, event type, IP address, success/failure
- Filter: By date range, by user, by event type
- Export: Download audit logs

---

## 11. Security Considerations

### 11.1 TOTP Security

- **Secret Storage**: TOTP secrets encrypted at rest (using Django's signing framework or encryption)
- **Token Validation**: Standard TOTP validation (±1 time window)
- **Backup Codes**: Hashed and stored securely, single-use only
- **Device Verification**: Require email confirmation when adding new device

### 11.2 Session Security

- **OTP Session**: Separate session marker for 2FA completion
- **Session Timeout**: Inactivity timeout, session expiry on logout
- **CSRF Protection**: All state-changing requests require CSRF token
- **Secure Cookies**: HTTPOnly, Secure, SameSite flags set

### 11.3 Access Control

- **Rate Limiting**: Limit login attempts, TOTP verification attempts
- **Audit Logging**: Log all authentication events for compliance
- **Lockout Policy**: Temporary lockout after N failed attempts
- **Admin Override**: Log all admin overrides for accountability
- **Per-user 2FA Toggle Controls**: Staff-only operations, CSRF-protected POST only, never GET
- **Admin Toggle Audit Trail**: Record actor, target user, previous state, new state, and optional reason in `ADMIN_OVERRIDE`

### 11.4 Backup Code Security

- **One-time Use**: Backup codes invalidated after use
- **Storage**: Stored hashed, not plaintext
- **Display**: Only shown once after generation
- **Recovery**: User cannot retrieve lost backup codes (encourage storage)

---

## 12. Edge Cases & Error Handling

### 12.1 Error Scenarios

| Scenario | Handling |
|----------|----------|
| User loses authenticator app | Offer backup code or recovery email |
| All backup codes used | Guide to device recovery or account recovery process |
| User tries to delete only device | Warn: will disable 2FA, require confirmation |
| Device sync issue (time drift) | Allow ±1 time window, suggest device time sync |
| Admin deletes user with active 2FA | Clean up associated TOTP/static devices |
| Grace period expired, 2FA not enabled | Prompt on next login, don't force yet (warnings) |
| Concurrent TOTP setup attempts | Lock setup, require completion or cancellation first |
| Admin enables 2FA for user without device | Mark enforced and direct user to TOTP setup on next access |
| Admin disables 2FA for already-disabled user | Treat as no-op, show informational message, still audit as attempted override |
| Two admins toggle same user concurrently | Last write wins; both actions logged with timestamps |

### 12.2 Recovery Flows

- **Lost Device**: User can verify identity via recovery email → get temporary codes
- **Lost Backup Codes**: User can regenerate (if device still active) or recover account
- **Account Lockout**: Admin can unlock or user can use recovery method

---

## 13. Implementation Phases

### Phase 1: Foundation (Week 1)
- [ ] Extend django-two-factor login flow
- [ ] Create UserProfile model
- [ ] Set up basic profile view (read-only)
- [ ] Create TOTP enablement flow

### Phase 2: Profile Management (Week 2)
- [ ] Add edit functionality to profile
- [ ] Implement device management
- [ ] Backup code generation and display
- [ ] Device add/remove/rename

### Phase 3: Admin Features (Week 3)
- [ ] Create GlobalTwoFactorSettings model
- [ ] Build admin settings panel
- [ ] User 2FA status view
- [ ] Audit log implementation

### Phase 4: Polish & Security (Week 4)
- [ ] Rate limiting
- [ ] Session timeout
- [ ] Comprehensive error handling
- [ ] Security audit
- [ ] UI/UX refinement

---

## 14. File Structure (Proposed)

```
drowning_sake/
├── apps/
│   └── auth_system/
│       ├── migrations/
│       ├── models.py                 # UserProfile, GlobalSettings, AuditLog
│       ├── views.py                  # Profile & TOTP views
│       ├── forms.py                  # Profile edit forms
│       ├── urls.py                   # Custom auth URLs
│       ├── utils.py                  # Helper functions
│       ├── decorators.py             # Custom permission decorators
│       └── admin.py                  # Django admin config
│
├── templates/
│   ├── base.html
│   ├── auth/
│   │   ├── login.html
│   │   ├── totp_verify.html
│   │   └── setup_totp.html
│   ├── profile/
│   │   ├── profile_base.html
│   │   ├── tabs/basic_info.html
│   │   ├── tabs/settings.html
│   │   └── settings/*.html
│   ├── admin/
│   │   ├── global_settings.html
│   │   ├── user_status.html
│   │   └── audit_log.html
│   └── components/
│       ├── alerts.html
│       ├── forms.html
│       └── cards.html
│
├── static/
│   ├── css/
│   │   └── style.css                 # Minimal classic styling
│   └── js/
│       └── profile.js                # Tab switching, interactions
│
└── drowning_sake/
    ├── settings.py                   # Already configured
    ├── urls.py                       # Include auth URLs
    └── ...
```

---

## 15. Dependencies & Configuration

### 15.1 Already Installed

```
django==6.0.3
django-otp
django-two-factor
```

### 15.2 Potential Additional Packages

- `qrcode` - QR code generation (for TOTP)
- `pillow` - Image processing (avatar upload)
- `django-cors-headers` - If API endpoints needed (optional)
- `django-ratelimit` - Rate limiting (optional but recommended)
- `channels` - For real-time updates (optional, future)

---

## 16. Configuration & Settings

### 16.1 Django Settings Updates

```python
# settings.py additions

# OTP & 2FA Configuration
OTP_TOTP_ISSUER = "drowning_sake"  # Display in authenticator apps

# Session & Security
SESSION_TIMEOUT = 30  # minutes
OTP_REQUIRED = True  # Require OTP for all users
OTP_GRACE_PERIOD = 0  # days

# Email Configuration (for recovery & notifications)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'  # Dev

# Custom Auth
AUTH_USER_MODEL = 'auth.User'  # Using default for now
LOGIN_URL = 'two_factor:login'
LOGIN_REDIRECT_URL = 'profile:view'
```

---

## 17. Success Criteria

✅ **Minimal Classic Design**: UI is clean, simple, no unnecessary elements  
✅ **TOTP Flow**: Users can enable/disable TOTP smoothly  
✅ **Profile Access**: Both user types access unified profile with appropriate permissions  
✅ **Admin Panel**: Admins can configure global 2FA settings  
✅ **Security**: TOTP tokens verified, backup codes hashed, audit logged  
✅ **Error Handling**: Graceful error messages for all failure scenarios  
✅ **Testing**: Unit & integration tests for core flows  
✅ **Documentation**: Code documented, setup instructions clear  

---

## 18. Future Enhancements

- SMS-based OTP (in addition to TOTP)
- WebAuthn/FIDO2 support
- Passwordless login
- Social authentication
- Two-factor backup recovery via support ticket
- Real-time notification of login attempts
- Geographic login restrictions
- Device fingerprinting
- Machine learning-based anomaly detection

---

**Document Status**: Ready for Implementation Phase 1


