from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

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
		TOTPDevice.objects.create(user=self.user, name="default", confirmed=True)
		StaticDevice.objects.create(user=self.user, name="backup", confirmed=True)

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
		self.assertFalse(TOTPDevice.objects.filter(user=self.user).exists())
		self.assertFalse(StaticDevice.objects.filter(user=self.user).exists())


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
			TOTPDevice.objects.filter(
				user=self.user, name="default", confirmed=False
			).exists()
		)

	@patch("django_otp.plugins.otp_totp.models.TOTPDevice.verify_token", return_value=True)
	def test_setup_totp_post_confirms_device_and_generates_backup_codes(self, _mock_verify):
		# Prime the setup flow so the default device exists.
		self.client.get(reverse("profile:setup_totp", kwargs={"user_id": self.user.id}))

		response = self.client.post(
			reverse("profile:setup_totp", kwargs={"user_id": self.user.id}),
			data={"token": "123456"},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(
			response.url,
			reverse("profile:show_backup_codes", kwargs={"user_id": self.user.id}),
		)

		device = TOTPDevice.objects.get(user=self.user, name="default")
		self.assertTrue(device.confirmed)

		backup_device = StaticDevice.objects.get(user=self.user, name="backup")
		self.assertEqual(StaticToken.objects.filter(device=backup_device).count(), 10)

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
		TOTPDevice.objects.create(user=self.user, name="default", confirmed=True)
		StaticDevice.objects.create(user=self.user, name="backup", confirmed=True)

		response = self.client.post(
			reverse("profile:disable_totp", kwargs={"user_id": self.user.id})
		)
		self.assertEqual(response.status_code, 302)
		self.assertFalse(TOTPDevice.objects.filter(user=self.user).exists())
		self.assertFalse(StaticDevice.objects.filter(user=self.user).exists())

		profile = UserProfile.objects.get(user=self.user)
		self.assertFalse(profile.totp_verified)

	@patch("django_otp.plugins.otp_totp.models.TOTPDevice.verify_token", return_value=True)
	def test_otp_challenge_verifies_and_redirects(self, _mock_verify):
		TOTPDevice.objects.create(user=self.user, name="default", confirmed=True)
		response = self.client.post(
			reverse("profile:otp_challenge") + "?next=" + reverse("profile:view"),
			data={"token": "123456", "next": reverse("profile:view")},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("profile:view"))
		self.assertTrue(self.client.session.get("otp_verified", False))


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

	def test_enforcement_redirects_user_with_device_to_otp_challenge(self):
		GlobalTwoFactorSettings.objects.update_or_create(
			pk=1,
			defaults={
				"enforce_2fa_globally": True,
				"require_totp_on_admin": False,
				"grace_period_days": 0,
			},
		)
		TOTPDevice.objects.create(user=self.user, name="default", confirmed=True)

		self.client.login(username="enforced", password="pass12345")
		response = self.client.get(reverse("profile:view"))
		self.assertEqual(response.status_code, 302)
		self.assertIn(reverse("profile:otp_challenge"), response.url)

