# 2FA Plugin Evaluation Specification (Minimum, Requirement-Driven)

Project: drowning_sake  
Date: 2026-04-08  
Status: Execution-ready draft

## 1. Objective

Evaluate these integrations in a single Django project with the same minimal UI/flow:
- `django-two-factor-auth`
- `django-otp`
- `django-mfa2`

Decision focus:
- Admin per-user enable/disable behavior
- Ease and safety of user 2FA reset
- Lost-device recovery practicality
- Integration/maintenance cost

## 2. Scope Boundaries

In scope:
- Current profile/admin behavior baseline from existing implementation
- Same routes/templates and policy behavior unless plugin capability prevents parity
- Env-driven backend selection via `TWO_FA_PLUGIN`
- Shared test + assessment process for all three plugin modes

Out of scope:
- UI redesign
- New auth factors outside required parity
- IAM/SSO integrations
- Non-essential platform optimizations

## 3. Requirement ID Scheme

- `FR-*` Functional requirement
- `NFR-*` Non-functional requirement
- `TR-*` Test requirement
- `AOR-*` Assessment output requirement
- `AG-*` Acceptance gate

## 4. Functional Requirements

- `FR-01` System must support plugin selection via `TWO_FA_PLUGIN=two_factor_auth|otp|mfa2`.
- `FR-02` User login must require a second factor when policy determines 2FA is required.
- `FR-03` User must be able to enroll TOTP from profile settings.
- `FR-04` Admin must be able to enable per-user 2FA enforcement from `/profile/admin/user-status/`.
- `FR-05` Admin must be able to disable per-user 2FA from `/profile/admin/user-status/`.
- `FR-06` Admin disable must support hard reset semantics: revoke user TOTP/static devices and clear verified state.
- `FR-07` Middleware policy must enforce global settings and per-user override consistently across plugin modes.
- `FR-08` Lost-device path must be supported via backup code or admin reset fallback.
- `FR-09` Sensitive events must be audit logged: setup, disable, reset, failed verification, admin override.

## 5. Non-Functional Requirements

- `NFR-01` Existing minimal/classic UI structure remains unchanged except required plugin-specific view wiring.
- `NFR-02` Security controls remain active: CSRF for state changes, auth checks for admin actions.
- `NFR-03` Plugin integration must use an internal adapter boundary (no plugin-specific logic scattered in templates).
- `NFR-04` Evaluation must be reproducible via local and Docker matrix commands.
- `NFR-05` Unsupported parity behavior must be documented as explicit limitation (not hidden workaround).

## 6. Test Requirements

- `TR-01` Contract tests validate shared adapter behavior for all plugin modes.
- `TR-02` Integration tests validate each adapter-to-plugin mapping.
- `TR-03` Policy tests validate global enforcement, admin enforcement, and per-user enforcement.
- `TR-04` Recovery tests validate backup code single-use and admin reset behavior.
- `TR-05` Authorization tests validate non-staff cannot perform admin 2FA actions.
- `TR-06` Audit tests validate actor/target/action/old/new state fields on admin overrides.

Reference execution and report template: `TEST_MATRIX.md`.

## 7. Assessment Output Requirements

- `AOR-01` Produce one report per plugin under `reports/`.
- `AOR-02` Each report must include pass/fail by test group and major caveats.
- `AOR-03` Each report must include weighted scoring (100 points):
  - Functional parity (35)
  - Security/recovery robustness (25)
  - Integration complexity (15)
  - Operational/admin usability (15)
  - Maintenance/docs health (10)
- `AOR-04` Each report must end with recommendation: `Adopt`, `Adopt with caveats`, or `Do not adopt`.

## 8. Acceptance Gates

- `AG-01` Wiring gate: `FR-01` and `NFR-03` implemented in code.
- `AG-02` Parity gate: `FR-02` to `FR-09` pass or have explicit limitation with risk note.
- `AG-03` Test gate: `TR-01` to `TR-06` executed for all plugin values.
- `AG-04` Reporting gate: `AOR-01` to `AOR-04` complete for all plugin values.
- `AG-05` Scope gate: no material expansion beyond Section 2 boundaries.

## 9. Delivery Artifacts

- This specification: `PLUGIN_EVALUATION_SPEC.md`
- Matrix commands/report template: `TEST_MATRIX.md`
- Adapter skeleton and selector: `auth_system/two_factor_backends/`
- Docker matrix draft: `docker-compose.test-matrix.yml`
- Final outputs: three plugin reports + one recommendation summary

