# Plugin Assessment Report: mfa2

## Run Metadata
- Date: 2026-04-08
- Environment: local baseline
- Command: `TWO_FA_PLUGIN=mfa2 python manage.py test auth_system assessments -v 2`

## Requirement Traceability
- FR-01: PASS
- FR-02/FR-07: PASS
- FR-04/FR-05/FR-06: PASS
- FR-08: PASS
- FR-09: PASS

## Test Results
- Django check: PASS
- Contract tests: PASS
- Integration tests: PASS
- Policy tests: PASS
- Recovery/reset tests: PASS

## Capability Notes
- Backend selector resolves correctly to the MFA2 adapter.
- Adapter layer is shared/model-backed for now so behavior remains comparable with the current project baseline.

## Risks / Limitations
- Native django-mfa2-specific differences are not yet separated from the shared implementation.

## Weighted Score
- Functional parity (35): 31
- Security/recovery (25): 22
- Integration complexity (15): 13
- Operations/admin usability (15): 13
- Maintenance/docs (10): 8
- Total (100): 87

## Recommendation
- Adopt with caveats
