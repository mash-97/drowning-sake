from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from auth_system.models import GlobalTwoFactorSettings


class AssessmentsViewTests(TestCase):
    def setUp(self):
        GlobalTwoFactorSettings.objects.update_or_create(
            pk=1,
            defaults={
                "enforce_2fa_globally": False,
                "require_totp_on_admin": False,
                "grace_period_days": 0,
            },
        )
        self.user = User.objects.create_user("user", "user@example.com", "pass12345")
        self.admin = User.objects.create_user(
            "staff", "staff@example.com", "pass12345", is_staff=True
        )

    def test_index_requires_login(self):
        response = self.client.get(reverse("assessments:index"))
        self.assertEqual(response.status_code, 302)

    def test_non_staff_is_redirected(self):
        self.client.login(username="user", password="pass12345")
        response = self.client.get(reverse("assessments:index"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("profile:view"))

    def test_staff_can_view_generated_report(self):
        call_command("generate_assessment_reports")
        self.client.login(username="staff", password="pass12345")

        response = self.client.get(reverse("assessments:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "two_factor_auth_report.md")

        detail_response = self.client.get(
            reverse("assessments:detail", kwargs={"report_name": "two_factor_auth_report.md"})
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Plugin Assessment Report")

    def test_staff_sees_assessments_link_in_navigation(self):
        self.client.login(username="staff", password="pass12345")
        response = self.client.get(reverse("profile:view"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("assessments:index"))

    def test_non_staff_does_not_see_assessments_link_in_navigation(self):
        self.client.login(username="user", password="pass12345")
        response = self.client.get(reverse("profile:view"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("assessments:index"))

    def test_assessments_link_is_active_on_assessments_pages(self):
        call_command("generate_assessment_reports")
        self.client.login(username="staff", password="pass12345")

        response = self.client.get(reverse("assessments:index"))
        self.assertContains(
            response,
            f'href="{reverse("assessments:index")}" class="active"',
        )

        detail_response = self.client.get(
            reverse("assessments:detail", kwargs={"report_name": "two_factor_auth_report.md"})
        )
        self.assertContains(
            detail_response,
            f'href="{reverse("assessments:index")}" class="active"',
        )

    def test_assessments_link_is_not_active_outside_assessments_pages(self):
        self.client.login(username="staff", password="pass12345")
        response = self.client.get(reverse("profile:view"))
        self.assertNotContains(
            response,
            f'href="{reverse("assessments:index")}" class="active"',
        )


class GenerateAssessmentReportsCommandTests(TestCase):
    def test_command_creates_reports(self):
        call_command("generate_assessment_reports")

        reports_dir = Path(settings.BASE_DIR) / "reports"
        self.assertTrue((reports_dir / "two_factor_auth_report.md").exists())
        self.assertTrue((reports_dir / "otp_report.md").exists())
        self.assertTrue((reports_dir / "mfa2_report.md").exists())


