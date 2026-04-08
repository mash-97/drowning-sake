from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from mfa.models import User_Keys
import pyotp

from .models import AuthenticationAuditLog, GlobalTwoFactorSettings, UserProfile


class IndexRedirectTests(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username="indexuser", email="index@example.com", password="pass12345"
		)

	def test_index_redirects_anonymous_user_to_login(self):
		response = self.client.get(reverse("index"))
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("login"))

	def test_index_redirects_authenticated_user_to_profile(self):
		self.client.login(username="indexuser", password="pass12345")
		response = self.client.get(reverse("index"))
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:view"))


class ProfileAccessTests(TestCase):
	def setUp(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": False,
				"require_totp_on_admin": False,
				"grace_period_days": 0,
			},
		)
		self.owner = User.objects.create_user(
			username="owner", email="owner@example.com", password="pass12345"
		)
		self.other_user = User.objects.create_user(
			username="other", email="other@example.com", password="pass12345"
		)
		self.admin = User.objects.create_user(
			username="admin",
			email="admin@example.com",
			password="pass12345",
			is_staff=True,
		)

	def test_profile_requires_login(self):
		response = self.client.get(reverse("profile:view"))
		self.assertEqual(response.status_code, 302)
		self.assertIn(reverse("login"), response.url)

	def test_user_can_access_own_profile_and_profile_is_created(self):
		self.client.login(username="owner", password="pass12345")
		response = self.client.get(reverse("profile:view"))
		self.assertEqual(response.status_code, 200)
		self.assertTrue(UserProfile.objects.filter(user=self.owner).exists())

	def test_non_admin_cannot_access_another_profile(self):
		self.client.login(username="owner", password="pass12345")
		response = self.client.get(
			reverse("profile:view_by_id", kwargs={"user_id": self.other_user.id})
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:view"))

	def test_admin_can_access_another_profile(self):
		self.client.login(username="admin", password="pass12345")
		response = self.client.get(
			reverse("profile:view_by_id", kwargs={"user_id": self.owner.id})
		)
		self.assertEqual(response.status_code, 200)


class AdminViewsTests(TestCase):
	def setUp(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": False,
				"require_totp_on_admin": False,
				"grace_period_days": 0,
			},
		)
		self.user = User.objects.create_user(
			username="user", email="user@example.com", password="pass12345"
		)
		self.admin = User.objects.create_user(
			username="admin",
			email="admin@example.com",
			password="pass12345",
			is_staff=True,
		)

	def test_non_admin_is_redirected_from_admin_settings(self):
		self.client.login(username="user", password="pass12345")
		response = self.client.get(reverse("profile:admin_settings"))
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:view"))

	def test_admin_can_view_admin_settings(self):
		self.client.login(username="admin", password="pass12345")
		response = self.client.get(reverse("profile:admin_settings"))
		self.assertEqual(response.status_code, 200)
		self.assertTrue(GlobalTwoFactorSettings.objects.exists())

	def test_admin_can_update_admin_settings(self):
		self.client.login(username="admin", password="pass12345")
		response = self.client.post(
			reverse("profile:admin_settings"),
			data={
				"enforce_2fa_globally": "on",
				"grace_period_days": 2,
				"allow_backup_codes": "on",
				"allow_multiple_devices": "on",
				"max_devices_per_user": 3,
				"require_totp_on_admin": "on",
				"session_timeout_minutes": 45,
				"allow_recovery_codes": "on",
			},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:admin_settings"))
		settings_obj = GlobalTwoFactorSettings.get_settings()
		self.assertTrue(settings_obj.enforce_2fa_globally)

	def test_non_admin_cannot_toggle_user_2fa_from_user_status(self):
		self.client.login(username="user", password="pass12345")
		response = self.client.post(
			reverse("profile:admin_user_status"),
			data={"target_user_id": self.user.id, "action": "enable"},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:view"))
		profile = UserProfile.objects.get_or_create(user=self.user)[0]
		self.assertFalse(profile.two_fa_enforced)

	def test_admin_can_enable_user_2fa_enforcement_from_user_status(self):
		self.client.login(username="admin", password="pass12345")
		response = self.client.post(
			reverse("profile:admin_user_status"),
			data={"target_user_id": self.user.id, "action": "enable"},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:admin_user_status"))

		profile = UserProfile.objects.get(user=self.user)
		self.assertTrue(profile.two_fa_enforced)

		audit_entry = AuthenticationAuditLog.objects.filter(
			user=self.admin,
			event_type="ADMIN_OVERRIDE",
			details__action="enable_user_2fa",
			details__target_user_id=self.user.id,
		).first()
		self.assertIsNotNone(audit_entry)

	def test_admin_can_disable_user_2fa_and_revoke_devices_from_user_status(self):
		profile = UserProfile.objects.get_or_create(user=self.user)[0]
		profile.two_fa_enforced = True
		profile.totp_verified = True
		profile.save()
		User_Keys.objects.create(
			username=self.user.username,
			key_type="TOTP",
			enabled=True,
			properties={"secret_key": pyotp.random_base32()},
		)
		User_Keys.objects.create(
			username=self.user.username,
			key_type="RECOVERY",
			enabled=True,
			properties={"secret_keys": []},
		)

		self.client.login(username="admin", password="pass12345")
		response = self.client.post(
			reverse("profile:admin_user_status"),
			data={"target_user_id": self.user.id, "action": "disable"},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:admin_user_status"))

		profile.refresh_from_db()
		self.assertFalse(profile.two_fa_enforced)
		self.assertFalse(profile.totp_verified)
		self.assertFalse(User_Keys.objects.filter(username=self.user.username, key_type="TOTP").exists())
		self.assertFalse(User_Keys.objects.filter(username=self.user.username, key_type="RECOVERY").exists())


class TotpFlowTests(TestCase):
	def setUp(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": False,
				"require_totp_on_admin": False,
				"grace_period_days": 0,
			},
		)
		self.user = User.objects.create_user(
			username="totpuser", email="totp@example.com", password="pass12345"
		)
		self.client.login(username="totpuser", password="pass12345")

	def test_setup_totp_get_creates_unconfirmed_device(self):
		response = self.client.get(
			reverse("profile:setup_totp", kwargs={"user_id": self.user.id})
		)
		self.assertEqual(response.status_code, 200)
		self.assertTrue(
			User_Keys.objects.filter(
				username=self.user.username, key_type="TOTP", enabled=False
			).exists()
		)

	def test_setup_totp_post_confirms_device_and_generates_backup_codes(self):
		# Prime the setup flow so the default device exists.
		self.client.get(reverse("profile:setup_totp", kwargs={"user_id": self.user.id}))
		pending_key = User_Keys.objects.filter(
			username=self.user.username, key_type="TOTP", enabled=False
		).order_by("-id").first()
		secret_key = pending_key.properties["secret_key"]
		token = pyotp.TOTP(secret_key).now()

		response = self.client.post(
			reverse("profile:setup_totp", kwargs={"user_id": self.user.id}),
			data={"token": token},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(
			response.url,
			reverse("profile:show_backup_codes", kwargs={"user_id": self.user.id}),
		)

		device = User_Keys.objects.filter(
			username=self.user.username, key_type="TOTP", enabled=True
		).first()
		self.assertIsNotNone(device)

		recovery_key = User_Keys.objects.filter(
			username=self.user.username, key_type="RECOVERY", enabled=True
		).first()
		self.assertEqual(len(recovery_key.properties.get("secret_keys", [])), 10)

		profile = UserProfile.objects.get(user=self.user)
		self.assertTrue(profile.totp_verified)
		self.assertTrue(
			AuthenticationAuditLog.objects.filter(user=self.user, event_type="2FA_SETUP").exists()
		)

	def test_show_backup_codes_consumes_session_value(self):
		session = self.client.session
		session["backup_codes"] = ["code1", "code2"]
		session.save()

		response = self.client.get(
			reverse("profile:show_backup_codes", kwargs={"user_id": self.user.id})
		)
		self.assertEqual(response.status_code, 200)
		self.assertNotIn("backup_codes", self.client.session)

	def test_disable_totp_deletes_devices_and_updates_profile(self):
		UserProfile.objects.get_or_create(user=self.user)
		User_Keys.objects.create(
			username=self.user.username,
			key_type="TOTP",
			enabled=True,
			properties={"secret_key": pyotp.random_base32()},
		)
		User_Keys.objects.create(
			username=self.user.username,
			key_type="RECOVERY",
			enabled=True,
			properties={"secret_keys": []},
		)

		response = self.client.post(
			reverse("profile:disable_totp", kwargs={"user_id": self.user.id})
		)
		self.assertEqual(response.status_code, 302)
		self.assertFalse(User_Keys.objects.filter(username=self.user.username, key_type="TOTP").exists())
		self.assertFalse(User_Keys.objects.filter(username=self.user.username, key_type="RECOVERY").exists())

		profile = UserProfile.objects.get(user=self.user)
		self.assertFalse(profile.totp_verified)

	def test_delete_device_view_removes_selected_mfa2_device(self):
		first = User_Keys.objects.create(
			username=self.user.username,
			key_type="TOTP",
			enabled=True,
			properties={"secret_key": pyotp.random_base32()},
		)
		second = User_Keys.objects.create(
			username=self.user.username,
			key_type="TOTP",
			enabled=True,
			properties={"secret_key": pyotp.random_base32()},
		)

		response = self.client.post(
			reverse("profile:delete_device", kwargs={"user_id": self.user.id, "device_id": first.id})
		)
		self.assertEqual(response.status_code, 302)
		self.assertFalse(User_Keys.objects.filter(pk=first.id).exists())
		self.assertTrue(User_Keys.objects.filter(pk=second.id).exists())


class TwoFactorEnforcementMiddlewareTests(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username="enforced", email="enforced@example.com", password="pass12345"
		)
		self.admin = User.objects.create_user(
			username="enforced_admin",
			email="enforced_admin@example.com",
			password="pass12345",
			is_staff=True,
		)

	def test_global_enforcement_redirects_user_without_device_to_setup(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": True,
				"require_totp_on_admin": False,
				"grace_period_days": 0,
			},
		)

		self.client.login(username="enforced", password="pass12345")
		response = self.client.get(reverse("profile:view"))

		self.assertEqual(response.status_code, 302)
		self.assertEqual(
			response.url,
			reverse("profile:setup_totp", kwargs={"user_id": self.user.id}),
		)

	def test_middleware_redirects_to_mfa_challenge_when_not_verified(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": True,
				"require_totp_on_admin": False,
				"grace_period_days": 0,
			},
		)
		User_Keys.objects.create(
			username=self.user.username,
			key_type="TOTP",
			enabled=True,
			properties={"secret_key": pyotp.random_base32()},
		)

		self.client.login(username="enforced", password="pass12345")
		response = self.client.get(reverse("profile:view"))
		self.assertEqual(response.status_code, 302)
		self.assertIn("/mfa/", response.url)

	def test_admin_enforcement_redirects_admin_without_device_to_setup(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": False,
				"require_totp_on_admin": True,
				"grace_period_days": 0,
			},
		)

		self.client.login(username="enforced_admin", password="pass12345")
		response = self.client.get(reverse("profile:view"))

		self.assertEqual(response.status_code, 302)
		self.assertEqual(
			response.url,
			reverse("profile:setup_totp", kwargs={"user_id": self.admin.id}),
		)

