# 2FA Plugin Test Matrix

This matrix defines the exact commands and report format for evaluating 2FA plugins in the same codebase.

## Scope

- Plugin selector: `TWO_FA_PLUGIN`
- Supported values:
  - `two_factor_auth`
  - `otp`
  - `mfa2`
- Current status: adapter skeleton added, runtime wiring pending.

## Requirement Traceability

- `FR-01`, `NFR-04` -> matrix command execution for all plugin values
- `FR-02`, `FR-07`, `TR-03` -> policy/enforcement test group
- `FR-04`, `FR-05`, `FR-06`, `TR-05`, `TR-06` -> admin toggle + audit test group
- `FR-08`, `TR-04` -> backup/lost-device/reset test group
- `FR-09` -> audit event verification in integration tests and reports
- `AOR-01`..`AOR-04` -> per-plugin report completeness

## Local Command Matrix

Run from project root (`/home/mrahman/tests/django-tests/drowning_sake`).

```bash
python manage.py check
python manage.py generate_assessment_reports
```

```bash
TWO_FA_PLUGIN=two_factor_auth python manage.py test auth_system -v 2
TWO_FA_PLUGIN=otp python manage.py test auth_system -v 2
TWO_FA_PLUGIN=mfa2 python manage.py test auth_system -v 2
```

Optional full-suite run:

```bash
TWO_FA_PLUGIN=two_factor_auth python manage.py test -v 2
TWO_FA_PLUGIN=otp python manage.py test -v 2
TWO_FA_PLUGIN=mfa2 python manage.py test -v 2
```

## Docker Command Matrix

Use `docker-compose.test-matrix.yml`.

```bash
docker compose -f docker-compose.test-matrix.yml run --rm -e TWO_FA_PLUGIN=two_factor_auth test
docker compose -f docker-compose.test-matrix.yml run --rm -e TWO_FA_PLUGIN=otp test
docker compose -f docker-compose.test-matrix.yml run --rm -e TWO_FA_PLUGIN=mfa2 test
```

## Required Report Format

Create one report per plugin in `reports/`:
- `reports/two_factor_auth_report.md`
- `reports/otp_report.md`
- `reports/mfa2_report.md`

Template:

```markdown
# Plugin Assessment Report: <plugin_name>

## Run Metadata
- Date:
- Commit/Branch:
- Environment:
- Command:

## Test Results
- Django check: PASS/FAIL
- Contract tests: PASS/FAIL
- Integration tests: PASS/FAIL
- Policy tests: PASS/FAIL
- Recovery/reset tests: PASS/FAIL

## Capability Notes
- Per-user enable/disable support:
- Reset user 2FA flow:
- Lost device recovery flow:

## Risks / Limitations
-

## Weighted Score
- Functional parity (35):
- Security/recovery (25):
- Integration complexity (15):
- Operations/admin usability (15):
- Maintenance/docs (10):
- Total (100):

## Recommendation
- Adopt / Adopt with caveats / Do not adopt
- Rationale:
```

## Minimum Acceptance

- All matrix commands execute.
- Results captured in three reports.
- Limitation notes are explicit when a plugin cannot meet parity.
- Every report maps outcomes to requirement IDs from `PLUGIN_EVALUATION_SPEC.md`.
- Staff can view generated reports at `/assessments/`.

