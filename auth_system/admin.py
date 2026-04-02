from django.contrib import admin
from .models import UserProfile, GlobalTwoFactorSettings, AuthenticationAuditLog


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone_number', 'totp_verified', 'created_at', 'updated_at']
    list_filter = ['totp_verified', 'created_at']
    search_fields = ['user__username', 'user__email', 'phone_number']
    readonly_fields = ['created_at', 'updated_at', 'last_totp_setup']
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Personal Information', {
            'fields': ('phone_number', 'avatar', 'bio')
        }),
        ('2FA Information', {
            'fields': ('totp_verified', 'two_fa_enforced', 'last_totp_setup')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(GlobalTwoFactorSettings)
class GlobalTwoFactorSettingsAdmin(admin.ModelAdmin):
    list_display = ['enforce_2fa_globally', 'grace_period_days', 'max_devices_per_user', 'updated_at']
    fieldsets = (
        ('Enforcement', {
            'fields': ('enforce_2fa_globally', 'grace_period_days', 'require_totp_on_admin')
        }),
        ('Device Settings', {
            'fields': ('allow_multiple_devices', 'max_devices_per_user')
        }),
        ('Backup & Recovery', {
            'fields': ('allow_backup_codes', 'allow_recovery_codes')
        }),
        ('Session', {
            'fields': ('session_timeout_minutes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def has_add_permission(self, request):
        # Only allow one instance
        return not GlobalTwoFactorSettings.objects.exists()


@admin.register(AuthenticationAuditLog)
class AuthenticationAuditLogAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'user', 'event_type', 'success', 'ip_address']
    list_filter = ['event_type', 'success', 'timestamp']
    search_fields = ['user__username', 'user__email', 'ip_address']
    readonly_fields = ['timestamp', 'user', 'event_type', 'ip_address', 'user_agent', 'success', 'details', 'session_id']
    
    def has_add_permission(self, request):
        # Prevent manual creation of audit logs
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Prevent deletion of audit logs
        return False

