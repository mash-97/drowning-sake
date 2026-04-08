from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render


def _reports_dir() -> Path:
    return Path(settings.BASE_DIR) / "reports"


def _is_safe_report_name(report_name: str) -> bool:
    return report_name.endswith(".md") and "/" not in report_name and ".." not in report_name


@login_required
def assessment_index_view(request):
    if not request.user.is_staff:
        messages.error(request, "You do not have permission to access this page.")
        return redirect("profile:view")

    reports_path = _reports_dir()
    reports = sorted([p.name for p in reports_path.glob("*.md")]) if reports_path.exists() else []

    context = {
        "reports": reports,
    }
    return render(request, "assessments/index.html", context)


@login_required
def assessment_report_detail_view(request, report_name):
    if not request.user.is_staff:
        messages.error(request, "You do not have permission to access this page.")
        return redirect("profile:view")

    if not _is_safe_report_name(report_name):
        messages.error(request, "Invalid report path.")
        return redirect("assessments:index")

    report_path = _reports_dir() / report_name
    if not report_path.exists():
        messages.error(request, "Report not found.")
        return redirect("assessments:index")

    context = {
        "report_name": report_name,
        "report_content": report_path.read_text(encoding="utf-8"),
    }
    return render(request, "assessments/report_detail.html", context)

