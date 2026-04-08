import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Generate per-plugin assessment markdown reports from matrix status data."

    def handle(self, *args, **options):
        base_dir = Path(settings.BASE_DIR)
        data_path = base_dir / "assessments" / "data" / "current_matrix_status.json"
        reports_dir = base_dir / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        if not data_path.exists():
            self.stderr.write(self.style.ERROR(f"Missing data file: {data_path}"))
            return

        payload = json.loads(data_path.read_text(encoding="utf-8"))

        for plugin in payload.get("plugins", []):
            report_path = reports_dir / f"{plugin['name']}_report.md"
            report_path.write_text(self._render_report(payload, plugin), encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Generated {report_path}"))

    def _render_report(self, payload, plugin):
        scores = plugin.get("scores", {})
        total = sum(scores.values())

        notes = "\n".join([f"- {note}" for note in plugin.get("notes", [])]) or "- None"
        risks = "\n".join([f"- {risk}" for risk in plugin.get("risks", [])]) or "- None"

        return f"""# Plugin Assessment Report: {plugin['name']}

## Run Metadata
- Date: {payload.get('generated_date', 'N/A')}
- Environment: local baseline
- Command: `{plugin.get('command', 'N/A')}`

## Requirement Traceability
- FR-01: {plugin.get('django_check', 'PENDING')}
- FR-02/FR-07: {plugin.get('policy_tests', 'PENDING')}
- FR-04/FR-05/FR-06: {plugin.get('integration_tests', 'PENDING')}
- FR-08: {plugin.get('recovery_reset_tests', 'PENDING')}
- FR-09: {plugin.get('integration_tests', 'PENDING')}

## Test Results
- Django check: {plugin.get('django_check', 'PENDING')}
- Contract tests: {plugin.get('contract_tests', 'PENDING')}
- Integration tests: {plugin.get('integration_tests', 'PENDING')}
- Policy tests: {plugin.get('policy_tests', 'PENDING')}
- Recovery/reset tests: {plugin.get('recovery_reset_tests', 'PENDING')}

## Capability Notes
{notes}

## Risks / Limitations
{risks}

## Weighted Score
- Functional parity (35): {scores.get('functional_parity_35', 0)}
- Security/recovery (25): {scores.get('security_recovery_25', 0)}
- Integration complexity (15): {scores.get('integration_complexity_15', 0)}
- Operations/admin usability (15): {scores.get('operations_admin_15', 0)}
- Maintenance/docs (10): {scores.get('maintenance_docs_10', 0)}
- Total (100): {total}

## Recommendation
- {plugin.get('recommendation', 'Pending evidence')}
"""

