from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from mfa.models import User_Keys
from mfa.helpers import is_mfa
from mfa.views import verify as mfa_verify
import pyotp
import qrcode
import io
import base64
import random
import string

from .models import UserProfile, GlobalTwoFactorSettings, AuthenticationAuditLog
from .forms import UserProfileForm, GlobalTwoFactorSettingsForm


def get_client_ip(request):
    """Extract client IP from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def log_audit_event(request, event_type, user=None, success=True, details=None):
    """Log authentication events to audit log."""
    if user is None:
        user = request.user if request.user.is_authenticated else None
    
    AuthenticationAuditLog.objects.create(
        user=user,
        event_type=event_type,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
        success=success,
        details=details,
        session_id=request.session.session_key
    )


def _get_user_totp_keys(user, enabled=True):
    return User_Keys.objects.filter(username=user.username, key_type='TOTP', enabled=enabled)


def _list_user_devices(user):
    return [
        {
            'id': key.id,
            'name': f'mfa2-totp-{key.id}',
            'confirmed_at': key.added_on,
        }
        for key in _get_user_totp_keys(user, enabled=True).order_by('id')
    ]


def _generate_recovery_codes(user, count=10):
    User_Keys.objects.filter(username=user.username, key_type='RECOVERY').delete()
    plain_codes = []
    hashed_codes = []
    for _ in range(count):
        code = ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(10))
        plain_codes.append(code)
        hashed_codes.append(make_password(code))

    User_Keys.objects.create(
        username=user.username,
        key_type='RECOVERY',
        enabled=True,
        properties={'secret_keys': hashed_codes},
    )
    return plain_codes


def _count_recovery_codes(user):
    recovery_key = User_Keys.objects.filter(username=user.username, key_type='RECOVERY', enabled=True).first()
    if not recovery_key:
        return 0
    return len((recovery_key.properties or {}).get('secret_keys', []))


# Add custom login view for mfa2 integration
@require_http_methods(['GET', 'POST'])
def custom_login_view(request):
    """
    Custom login view that handles MFA verification flow using django-mfa2.
    If user has MFA enabled, they are directed to MFA verification instead of direct login.
    """
    if request.user.is_authenticated:
        return redirect('profile:view')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            
            # Authenticate and log in the user
            auth_login(request, user)
            
            # Check if user has MFA enabled
            has_mfa = User_Keys.objects.filter(
                username=user.username,
                key_type='TOTP',
                enabled=True
            ).exists()
            
            if has_mfa:
                # Redirect to MFA verification
                log_audit_event(request, 'LOGIN_ATTEMPT', user, success=True, details={'method': 'username_password'})
                next_url = request.POST.get('next') or reverse('profile:view')
                # mfa_verify expects the view to handle it via middleware or explicit call
                request.session['mfa_next'] = next_url
                response = mfa_verify(request, user.username)
                if response:
                    log_audit_event(request, 'REDIRECTED_TO_MFA', user, details={'method': 'mfa_verify'})
                    return response
                # If no response from mfa_verify, continue normally
                log_audit_event(request, 'LOGIN_SUCCESS', user, details={'method': 'username_password_with_mfa'})
                return redirect(next_url)
            else:
                # Direct login for users without MFA
                log_audit_event(request, 'LOGIN_SUCCESS', user, details={'method': 'username_password'})
                next_url = request.POST.get('next') or reverse('profile:view')
                return redirect(next_url)
        else:
            # Log failed attempt
            username = request.POST.get('username', 'unknown')
            log_audit_event(request, 'LOGIN_FAILED', success=False, details={'username': username})
    else:
        form = AuthenticationForm()
    
    context = {
        'form': form,
        'next': request.GET.get('next', ''),
    }
    return render(request, 'registration/login.html', context)


def _disable_user_2fa(user):
    User_Keys.objects.filter(username=user.username, key_type__in=['TOTP', 'RECOVERY']).delete()


@login_required
def profile_view(request, user_id=None):
    """Display user profile page with tabs for basic info and settings."""
    
    # If no user_id provided, show current user's profile
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions: User can only view own profile unless admin
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this profile.')
        return redirect('profile:view')
    
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=profile_user)
    
    totp_devices = _list_user_devices(profile_user)
    backup_codes_count = _count_recovery_codes(profile_user)
    
    context = {
        'profile': profile,
        'profile_user': profile_user,
        'totp_devices': totp_devices,
        'backup_devices': [],
        'backup_codes_count': backup_codes_count,
        'has_2fa_enabled': bool(totp_devices),
    }
    
    return render(request, 'profile/tabs/basic_info.html', context)


@login_required
def profile_edit_view(request, user_id=None):
    """Edit user profile basic information."""
    
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit this profile.')
        return redirect('profile:view')
    
    profile, created = UserProfile.objects.get_or_create(user=profile_user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile, user=profile_user)
        if form.is_valid():
            form.save()
            log_audit_event(request, 'PROFILE_UPDATED', profile_user)
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile:view_by_id', user_id=profile_user.id)
    else:
        form = UserProfileForm(instance=profile, user=profile_user)
    
    context = {
        'form': form,
        'profile': profile,
        'profile_user': profile_user,
    }
    
    return render(request, 'profile/tabs/basic_info_edit.html', context)


@login_required
@require_http_methods(['GET', 'POST'])
def setup_totp_view(request, user_id=None):
    """Setup TOTP for user."""
    
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to modify this profile.')
        return redirect('profile:view')
    
    profile, created = UserProfile.objects.get_or_create(user=profile_user)
    
    if request.method == 'GET':
        if _get_user_totp_keys(profile_user, enabled=True).exists():
            messages.info(request, 'TOTP is already enabled for this user.')
            return redirect('profile:totp_settings', user_id=profile_user.id)

        # Keep only one pending enrollment key per user.
        _get_user_totp_keys(profile_user, enabled=False).delete()
        secret_key = pyotp.random_base32()
        pending_key = User_Keys.objects.create(
            username=profile_user.username,
            key_type='TOTP',
            enabled=False,
            properties={'secret_key': secret_key},
        )

        totp_url = pyotp.totp.TOTP(secret_key).provisioning_uri(
            str(profile_user.username), issuer_name='drowning_sake'
        )
        qr = qrcode.QRCode()
        qr.add_data(totp_url)
        qr.make()
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        context = {
            'profile_user': profile_user,
            'qr_code': f'data:image/png;base64,{img_str}',
            'secret_key': pending_key.properties.get('secret_key'),
        }
        
        return render(request, 'profile/settings/setup_totp.html', context)
    
    elif request.method == 'POST':
        token = request.POST.get('token', '').strip()

        pending_key = _get_user_totp_keys(profile_user, enabled=False).order_by('-id').first()
        secret_key = (pending_key.properties or {}).get('secret_key') if pending_key else None

        if pending_key and secret_key and pyotp.TOTP(secret_key).verify(token, valid_window=1):
            pending_key.enabled = True
            pending_key.last_used = timezone.now()
            pending_key.save(update_fields=['enabled', 'last_used'])

            backup_codes = _generate_recovery_codes(profile_user, count=10)
            
            profile.totp_verified = True
            profile.last_totp_setup = timezone.now()
            profile.save()
            
            log_audit_event(request, '2FA_SETUP', profile_user, details={'device': 'totp'})
            
            # Redirect to display backup codes
            request.session['backup_codes'] = backup_codes
            return redirect('profile:show_backup_codes', user_id=profile_user.id)
        else:
            messages.error(request, 'Invalid token. Please try again.')
            return redirect('profile:setup_totp', user_id=profile_user.id)


@login_required
def show_backup_codes_view(request, user_id=None):
    """Display backup codes one time after TOTP setup."""
    
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this.')
        return redirect('profile:view')
    
    backup_codes = request.session.get('backup_codes', [])
    
    if not backup_codes:
        messages.info(request, 'No backup codes to display.')
        return redirect('profile:totp_settings', user_id=profile_user.id)
    
    # Clear from session after first display
    if 'backup_codes' in request.session:
        del request.session['backup_codes']
    
    context = {
        'profile_user': profile_user,
        'backup_codes': backup_codes,
    }
    
    return render(request, 'profile/settings/backup_codes.html', context)


@login_required
def totp_settings_view(request, user_id=None):
    """View and manage TOTP settings."""
    
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this.')
        return redirect('profile:view')
    
    profile, created = UserProfile.objects.get_or_create(user=profile_user)
    totp_devices = _list_user_devices(profile_user)
    
    context = {
        'profile_user': profile_user,
        'profile': profile,
        'totp_devices': totp_devices,
        'has_2fa_enabled': bool(totp_devices),
    }
    
    return render(request, 'profile/settings/totp_status.html', context)


@login_required
@require_http_methods(['POST'])
def disable_totp_view(request, user_id=None):
    """Disable TOTP for user."""
    
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to modify this.')
        return redirect('profile:view')
    
    _disable_user_2fa(profile_user)
    
    profile, created = UserProfile.objects.get_or_create(user=profile_user)
    profile.totp_verified = False
    profile.save()
    
    log_audit_event(request, '2FA_DISABLE', profile_user)
    messages.success(request, 'Two-factor authentication disabled.')
    
    return redirect('profile:totp_settings', user_id=profile_user.id)


@login_required
def device_list_view(request, user_id=None):
    """List all TOTP devices."""
    
    if user_id is None:
        user_id = request.user.id
    
    profile_user = get_object_or_404(User, pk=user_id)
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this.')
        return redirect('profile:view')
    
    totp_devices = _list_user_devices(profile_user)
    
    context = {
        'profile_user': profile_user,
        'totp_devices': totp_devices,
    }
    
    return render(request, 'profile/settings/device_list.html', context)


@login_required
@require_http_methods(['POST'])
def delete_device_view(request, user_id, device_id):
    """Delete a TOTP device."""
    
    profile_user = get_object_or_404(User, pk=user_id)
    key = get_object_or_404(User_Keys, pk=device_id, username=profile_user.username, key_type='TOTP')
    
    # Check permissions
    if request.user != profile_user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to modify this.')
        return redirect('profile:view')
    
    # Check if this is the last device
    remaining_devices = _get_user_totp_keys(profile_user, enabled=True).count()
    if remaining_devices == 1:
        messages.warning(request, 'This is your only device. Deleting it will disable 2FA.')
    
    key.delete()
    log_audit_event(request, 'DEVICE_REMOVE', profile_user, details={'device_name': 'totp'})
    messages.success(request, 'Device deleted successfully.')
    
    return redirect('profile:device_list', user_id=profile_user.id)


# Admin views
@login_required
def global_2fa_settings_view(request):
    """Admin view for global 2FA settings."""
    
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('profile:view')
    
    settings = GlobalTwoFactorSettings.get_settings()
    
    if request.method == 'POST':
        form = GlobalTwoFactorSettingsForm(request.POST, instance=settings)
        if form.is_valid():
            form.save()
            log_audit_event(request, 'ADMIN_OVERRIDE', request.user, details={'action': 'updated_global_2fa_settings'})
            messages.success(request, 'Global 2FA settings updated successfully!')
            return redirect('profile:admin_settings')
    else:
        form = GlobalTwoFactorSettingsForm(instance=settings)
    
    context = {
        'profile_user': request.user,
        'form': form,
        'settings': settings,
    }
    
    return render(request, 'admin/global_settings.html', context)


@login_required
def user_2fa_status_view(request):
    """Admin view for user 2FA status overview."""
    
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('profile:view')
    
    if request.method == 'POST':
        target_user_id = request.POST.get('target_user_id')
        action = request.POST.get('action')

        if not target_user_id or action not in {'enable', 'disable'}:
            messages.error(request, 'Invalid action request.')
            return redirect('profile:admin_user_status')

        target_user = get_object_or_404(User, pk=target_user_id)
        profile, _ = UserProfile.objects.get_or_create(user=target_user)
        previous_state = profile.two_fa_enforced

        if action == 'enable':
            profile.two_fa_enforced = True
            profile.save(update_fields=['two_fa_enforced', 'updated_at'])

            if previous_state:
                messages.info(request, f'2FA enforcement was already enabled for {target_user.username}.')
            else:
                messages.success(request, f'2FA enforcement enabled for {target_user.username}.')

        elif action == 'disable':
            profile.two_fa_enforced = False
            profile.totp_verified = False
            profile.save(update_fields=['two_fa_enforced', 'totp_verified', 'updated_at'])

            # Disable active factors so login flow no longer prompts for OTP.
            _disable_user_2fa(target_user)

            if previous_state:
                messages.success(request, f'2FA disabled for {target_user.username}.')
            else:
                messages.info(request, f'2FA was already disabled for {target_user.username}.')

        log_audit_event(
            request,
            'ADMIN_OVERRIDE',
            request.user,
            details={
                'action': f'{action}_user_2fa',
                'target_user_id': target_user.id,
                'target_username': target_user.username,
                'previous_two_fa_enforced': previous_state,
                'new_two_fa_enforced': profile.two_fa_enforced,
            }
        )

        return redirect('profile:admin_user_status')

    users = User.objects.all()
    user_statuses = []
    
    for user in users:
        totp_devices = _list_user_devices(user)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        user_statuses.append({
            'user': user,
            'has_2fa': bool(totp_devices),
            'device_count': len(totp_devices),
            'last_login': user.last_login,
            'is_enforced': profile.two_fa_enforced,
        })
    
    context = {
        'user_statuses': user_statuses,
        'profile_user': request.user,
    }
    
    return render(request, 'admin/user_status.html', context)


@login_required
def audit_log_view(request):
    """Admin view for authentication audit logs."""
    
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('profile:view')
    
    logs = AuthenticationAuditLog.objects.all()[:100]  # Last 100 logs
    
    context = {
        'logs': logs,
        'profile_user': request.user,
    }
    
    return render(request, 'admin/audit_log.html', context)

