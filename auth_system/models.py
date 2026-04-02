from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """Extended user profile with TOTP and personal information."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name='profile')
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    two_fa_enforced = models.BooleanField(default=False)
    last_totp_setup = models.DateTimeField(null=True, blank=True)
    totp_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f"Profile of {self.user.username}"


class GlobalTwoFactorSettings(models.Model):
    """Singleton model for global 2FA settings managed by admins."""
    enforce_2fa_globally = models.BooleanField(default=False)
    grace_period_days = models.IntegerField(default=0)
    allow_backup_codes = models.BooleanField(default=True)
    allow_multiple_devices = models.BooleanField(default=True)
    max_devices_per_user = models.IntegerField(default=5)
    require_totp_on_admin = models.BooleanField(default=True)
    session_timeout_minutes = models.IntegerField(default=30)
    allow_recovery_codes = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Global Two Factor Settings'
        verbose_name_plural = 'Global Two Factor Settings'

    def __str__(self):
        return 'Global 2FA Settings'

    @classmethod
    def get_settings(cls):
        """Get or create singleton instance."""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj


class AuthenticationAuditLog(models.Model):
    """Log for all authentication-related events."""
    
    EVENT_CHOICES = [
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('FAILED_LOGIN', 'Failed Login'),
        ('2FA_SETUP', '2FA Setup'),
        ('2FA_DISABLE', '2FA Disabled'),
        ('DEVICE_ADD', 'Device Added'),
        ('DEVICE_REMOVE', 'Device Removed'),
        ('BACKUP_CODES_GENERATED', 'Backup Codes Generated'),
        ('BACKUP_CODE_USED', 'Backup Code Used'),
        ('FAILED_2FA_ATTEMPT', 'Failed 2FA Attempt'),
        ('SESSION_EXPIRED', 'Session Expired'),
        ('ADMIN_OVERRIDE', 'Admin Override'),
        ('PROFILE_UPDATED', 'Profile Updated'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    event_type = models.CharField(max_length=50, choices=EVENT_CHOICES)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    success = models.BooleanField(default=True)
    details = models.JSONField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        verbose_name = 'Authentication Audit Log'
        verbose_name_plural = 'Authentication Audit Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['event_type', '-timestamp']),
        ]

    def __str__(self):
        return f"{self.user} - {self.event_type} - {self.timestamp}"
