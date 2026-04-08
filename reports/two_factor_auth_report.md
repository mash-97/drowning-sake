# Plugin Assessment Report: two_factor_auth

## Run Metadata
- Date: 2026-04-08
- Environment: local baseline
- Command: `TWO_FA_PLUGIN=two_factor_auth python manage.py test auth_system assessments -v 2`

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
- Current implementation baseline remains compatible with the existing django-two-factor-auth flow.
- Adapter layer is now active and verified by tests.
- Current backend implementations are shared/model-backed, not yet native plugin-specific integrations.

## Risks / Limitations
- Plugin-specific behavior differences remain to be explored for a full apples-to-apples comparison.

## Weighted Score
- Functional parity (35): 32
- Security/recovery (25): 23
- Integration complexity (15): 12
- Operations/admin usability (15): 13
- Maintenance/docs (10): 8
- Total (100): 88

## Recommendation
- Adopt with caveats
