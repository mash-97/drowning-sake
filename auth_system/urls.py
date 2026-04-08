from django.urls import path
from . import views
app_name = 'profile'
urlpatterns = [
    path('otp-challenge/', views.otp_challenge_view, name='otp_challenge'),
    # Profile views
    path('', views.profile_view, name='view'),
    path('<int:user_id>/', views.profile_view, name='view_by_id'),
    path('<int:user_id>/edit/', views.profile_edit_view, name='edit'),
    # TOTP/2FA settings
    path('<int:user_id>/settings/', views.totp_settings_view, name='totp_settings'),
    path('<int:user_id>/setup-totp/', views.setup_totp_view, name='setup_totp'),
    path('<int:user_id>/show-backup-codes/', views.show_backup_codes_view, name='show_backup_codes'),
    path('<int:user_id>/disable-totp/', views.disable_totp_view, name='disable_totp'),
    # Device management
    path('<int:user_id>/devices/', views.device_list_view, name='device_list'),
    path('<int:user_id>/devices/<int:device_id>/delete/', views.delete_device_view, name='delete_device'),
    # Admin routes
    path('admin/settings/', views.global_2fa_settings_view, name='admin_settings'),
    path('admin/user-status/', views.user_2fa_status_view, name='admin_user_status'),
    path('admin/audit-log/', views.audit_log_view, name='admin_audit_log'),
]
