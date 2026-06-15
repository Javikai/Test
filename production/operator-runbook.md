# Production Operator Runbook

## Purpose

This runbook describes the current production-shaped local workflow for Vyu. It is intended for operators and engineers who need to generate artifacts, persist queryable records, inspect stored runs, and run readiness checks before pilot-style review.

The workflow is still local and deterministic. It does not replace production deployment, security, privacy, regulatory, or clinical validation.

## Prerequisites

- Run commands from the repository root.
- Use Python 3.11 or newer.
- Confirm the source registry contains approved records for local artifact generation:
  - `dummy_corpus`
  - `golden_questions`
- Confirm the intended tenant/workspace scope for this local run:
  - tenant: `local_tenant`
  - workspace: `local_workspace`

## Standard Local Production-Shaped Run

### 1. Regenerate Intake Metadata

```bash
python scripts/phase0_intake.py --manifest upstreams.yaml --root . --output UPSTREAM_LOCK.json --markdown docs/phase0/license-inventory.md
```

Expected result:

- `UPSTREAM_LOCK.json` is written.
- `docs/phase0/license-inventory.md` is written.
- Command exits `0`.

### 2. Generate Artifacts and Persist SQLite Records

```bash
python scripts/run_phase_outputs.py --root . --output-dir outputs --source-registry config/source_registry.example.json --sqlite-db outputs/production.sqlite
```

Expected result:

- `outputs/artifact_manifest.json` exists.
- `outputs/run_summary.json` exists.
- `outputs/evaluation/runs.jsonl` exists.
- `outputs/production.sqlite` exists.
- `outputs/phase2` through `outputs/phase7` contain persisted artifacts.
- SQLite contains:
  - artifact manifest
  - evaluation run
  - production audit events
  - production schema version metadata
  - production migration history
  - pending review task, when the generated governance box requires human review
  - connector health record
  - staged connector validation record
  - privacy approval records, when PHI/ePHI gate decisions are recorded for the run
  - readiness check results, after readiness checks are run

### 3. Inspect the Stored Run

```bash
python scripts/inspect_production_store.py --sqlite-db outputs/production.sqlite --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace
```

Expected result:

- Command exits `0`.
- JSON output includes:
  - `artifact_manifest`
  - `evaluation_runs`
  - `review_tasks`
  - `connector_health_records`
  - `connector_validation_records`
  - `privacy_approval_records`
  - `readiness_check_results`
  - `audit_events`

For the standard local fixture, `review_tasks` includes pending `review-local-phase-output-run` because the generated governance box requires human review. Reviewer decisions are visible in `review_tasks[].decision` after approval or rejection.
Connector readiness evidence is visible in `connector_health_records` and `connector_validation_records`.
Privacy gate decision evidence is visible in `privacy_approval_records` when approval records were persisted for the run.
Readiness check result evidence is visible in `readiness_check_results` after `scripts/check_production_readiness.py` is run.
Prompt-injection, citation-policy, and final report-export decisions are visible in `audit_events` as `prompt_injection_decision_recorded`, `citation_policy_decision_recorded`, and `report_export_decision_recorded` when report export is called with production storage.
The readiness command requires the reviewer decision and approved report export steps to run first for the standard pilot-style fixture.

The command should fail if tenant/workspace scope is wrong.

### 4. Inspect the Reviewer Queue

```bash
python scripts/inspect_review_queue.py --sqlite-db outputs/production.sqlite --tenant-id local_tenant --workspace-id local_workspace --user-id reviewer-1 --role reviewer --status pending --run-id local-phase-output-run
```

Expected result:

- Command exits `0` for an authorized reviewer principal.
- JSON output has `"reason": "review_queue_loaded"`.
- JSON output includes `review_tasks` filtered to pending tasks for the requested tenant/workspace and run.
- The standard local fixture includes `review-local-phase-output-run`.

The same list behavior is documented as a route contract in `docs/production/reviewer-queue-api.md`.

### 5. Record a Reviewer Decision

```bash
python scripts/record_review_decision.py --sqlite-db outputs/production.sqlite --review-id review-local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace --user-id reviewer-1 --role reviewer --decision approve --comment "Evidence reviewed for export." --decided-at 2026-06-15T00:05:00Z
```

Expected result:

- Command exits `0` for an authorized reviewer principal.
- JSON output has `"reason": "review_decision_recorded"`.
- JSON output includes `review_task.status` as `approved`.
- SQLite contains a `review_decision_recorded` audit event for the run.

Use `--decision reject` to record a rejection. Researcher-role principals should receive `review_decision_not_authorized` and leave the task pending.

### 6. Export an Approved Report

```bash
python scripts/export_report_from_store.py --sqlite-db outputs/production.sqlite --output-dir outputs --review-id review-local-phase-output-run --user-id reviewer-1 --role reviewer --report-type research_report --report-output outputs/exported/research_report.md --exported-at 2026-06-15T00:06:00Z
```

Expected result:

- Command exits `0` after the review task is approved.
- JSON output has `"reason": "export_allowed"`.
- `outputs/exported/research_report.md` is written.
- SQLite contains `prompt_injection_decision_recorded`, `citation_policy_decision_recorded`, and `report_export_decision_recorded` audit events for the run.

If the review task is still pending, the command exits non-zero with `"reason": "review_required"` and does not write the report file.

### 7. Run Readiness Checks

```bash
python scripts/check_production_readiness.py --sqlite-db outputs/production.sqlite --artifact-manifest outputs/artifact_manifest.json --run-summary outputs/run_summary.json --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace
```

Expected result:

- Command exits `0`.
- JSON output has `"status": "pass"`.
- Every check has `"passed": true`.
- SQLite contains a scoped `readiness_check_results` record for the run.
- The `review_approval_present` and `report_export_audit_present` checks pass only after the review task is approved and report export records an allowed decision.

### 8. Summarize Production Observability

```bash
python scripts/summarize_production_observability.py --sqlite-db outputs/production.sqlite --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace
```

Expected result:

- Command exits `0` for the correct tenant/workspace scope.
- JSON output has `"status": "ok"` after readiness passes.
- JSON output includes `readiness.latest_status`, `review.status_counts`, `connectors.health_status_counts`, `connectors.validation_status_counts`, `report_export.allowed_count`, and `audit_events.event_type_counts`.
- If review approval, readiness, or allowed report export is missing, JSON output has `"status": "attention"` and machine-readable `attention_reasons`.

### 9. Run an Incident Recovery Drill

```bash
python scripts/run_incident_recovery_drill.py --sqlite-db outputs/production.sqlite --backup outputs/drill_production_backup.json --restored-sqlite-db outputs/drill_restored_production.sqlite --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace
```

Expected result:

- Command exits `0` for the correct tenant/workspace scope.
- JSON output has `"status": "pass"` when backup counts match restored counts.
- JSON output includes `incident.detected`, `incident.attention_reasons`, `backup.counts`, `restore.counts`, `restore.counts_match_backup`, `restored_scope_inspection.inspectable`, and `restored_observability.status`.
- Wrong tenant/workspace scope exits non-zero before backup export.

Save the JSON output to `outputs/incident_recovery_drill.json` when building a compliance evidence bundle.

### 10. Build a Compliance Evidence Bundle

```bash
python scripts/build_compliance_evidence_bundle.py --sqlite-db outputs/production.sqlite --artifact-manifest outputs/artifact_manifest.json --source-registry config/source_registry.example.json --backup outputs/production_backup.json --drill-json outputs/incident_recovery_drill.json --output outputs/compliance_evidence_bundle.json --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace
```

Expected result:

- Command exits `0` for the correct tenant/workspace scope.
- `outputs/compliance_evidence_bundle.json` exists.
- JSON output has `"status": "ready_for_pilot_review"` when required local evidence is present.
- JSON output includes `policy_documents`, `source_approval`, `readiness`, `review`, `report_export`, `observability`, `backup`, `incident_recovery_drill`, `attestations`, and `scoped_inspection`.
- Wrong tenant/workspace scope exits non-zero before writing the bundle.

### 11. Record a Compliance Attestation

```bash
python scripts/record_compliance_attestation.py --bundle outputs/compliance_evidence_bundle.json --attestations outputs/compliance_attestations.jsonl --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace --approver-id privacy-owner --approver-role privacy_owner --decision approve --comment "Privacy evidence reviewed for pilot intake." --attested-at 2026-06-15T00:30:00Z
```

Expected result:

- Command exits `0` for a matching bundle scope.
- `outputs/compliance_attestations.jsonl` exists.
- JSON output includes `decision`, `approver_role`, `bundle_status`, and `bundle_sha256`.
- `approve` is accepted only when `outputs/compliance_evidence_bundle.json` has `"status": "ready_for_pilot_review"`.
- Wrong tenant/workspace scope exits non-zero before appending a record.

To include matching attestation counts in a later bundle output, add `--attestations outputs/compliance_attestations.jsonl` to the bundle command.

### 12. Build a Pilot Release Decision

```bash
python scripts/build_pilot_release_decision.py --bundle outputs/compliance_evidence_bundle.json --attestations outputs/compliance_attestations.jsonl --output outputs/pilot_release_decision.json --run-id local-phase-output-run --tenant-id local_tenant --workspace-id local_workspace --required-approver-role privacy_owner --required-approver-role security_owner --decided-at 2026-06-15T00:50:00Z
```

Expected result:

- Command exits `0` for a matching bundle scope.
- `outputs/pilot_release_decision.json` exists.
- JSON output has `"status": "approved_for_pilot"` when the bundle is ready and required latest approver attestations are approved.
- JSON output has `"status": "blocked"` with `blocking_reasons` such as `required_attestation_missing:security_owner` when required evidence is missing.
- Wrong tenant/workspace scope exits non-zero before writing the decision.

### 13. Export and Restore a Production Backup

```bash
python scripts/backup_production_store.py export --sqlite-db outputs/production.sqlite --backup outputs/production_backup.json
```

Expected result:

- Command exits `0`.
- `outputs/production_backup.json` exists.
- JSON output includes artifact manifest, evaluation run, connector health, staged connector validation, privacy approval, readiness check result, and audit event counts.
- If review tasks are recorded for a run, JSON output also includes a review task count.

Restore into a fresh SQLite file to verify recoverability:

```bash
python scripts/backup_production_store.py restore --backup outputs/production_backup.json --sqlite-db outputs/restored_production.sqlite
```

Expected result:

- Command exits `0`.
- `outputs/restored_production.sqlite` exists.
- JSON output reports restored artifact manifest, evaluation run, connector health, staged connector validation, privacy approval, readiness check result, and audit event counts.
- If review tasks were present in the backup, JSON output also reports restored review task counts.

Inspect the restored database with the same scoped inspection command by replacing `outputs/production.sqlite` with `outputs/restored_production.sqlite`.

### 14. Run Automated Tests

```bash
python -m unittest discover
```

Expected result:

- All non-live tests pass.
- Live PubMed test remains skipped unless `VYU_RUN_LIVE_PUBMED_TESTS=1` is set.

## Readiness Checks

The readiness command currently validates:

| Check | Meaning |
| --- | --- |
| `scoped_manifest_access` | Manifest can be read with the provided tenant/workspace scope |
| `schema_version_current` | SQLite storage schema is on the expected production schema version |
| `migration_history_present` | Migration history includes the current production schema version |
| `approved_sources_present` | Manifest contains approved source records |
| `artifact_checksums_present` | Every artifact has a SHA-256 checksum |
| `artifact_checksums_match_files` | Manifest checksums match files on disk |
| `evaluation_run_present` | Evaluation evidence exists for the run |
| `audit_events_present` | Required production audit events exist |
| `review_approval_present` | A scoped review task is approved for the run |
| `report_export_audit_present` | An allowed report-export decision audit event exists for the run |
| `connector_health_present` | At least one passing connector health record exists for the run scope |
| `connector_validation_present` | At least one passing staged connector validation record exists for the run scope |
| `run_summary_consistent` | Machine-readable run summary matches the artifact manifest |
| `wrong_scope_rejected` | Incorrect tenant/workspace access is blocked |

## Failure Triage

### `schema_version_current`

Likely causes:

- SQLite database was created by an older version of the production storage adapter.
- The schema metadata table is missing or was manually edited.
- A future migration changed the expected schema version without updating the local database.

Recommended action:

1. Re-run artifact generation with `--sqlite-db outputs/production.sqlite`.
2. If the check still fails, export a backup before running any future migration or rebuild step.
3. Re-run readiness checks.

### `migration_history_present`

Likely causes:

- SQLite database was created before migration history tracking existed.
- The migration history table is missing or was manually edited.
- Schema metadata and migration history are from different database builds.

Recommended action:

1. Re-run artifact generation with `--sqlite-db outputs/production.sqlite`.
2. Export a fresh backup after readiness passes.
3. Re-run readiness checks.

### `scoped_manifest_access`

Likely causes:

- Wrong `--run-id`.
- Wrong `--tenant-id` or `--workspace-id`.
- SQLite database was not generated with `--sqlite-db`.
- Manifest was not saved to SQLite.

Recommended action:

1. Re-run artifact generation with `--sqlite-db outputs/production.sqlite`.
2. Inspect the database with the expected tenant/workspace scope.
3. Confirm the manifest uses `local_tenant` and `local_workspace` for local runs.

### `approved_sources_present`

Likely causes:

- Artifact generation was run without `--source-registry`.
- `config/source_registry.example.json` is missing `dummy_corpus` or `golden_questions`.
- Source records are not marked `approved`.
- Source records are missing `approved_by` or `approved_at`.

Recommended action:

1. Confirm the registry file contains approved source records.
2. Re-run artifact generation with `--source-registry config/source_registry.example.json`.
3. Re-run readiness checks.

### `artifact_checksums_present`

Likely causes:

- Artifact manifest was manually edited.
- Artifact generation did not complete.
- A custom artifact record was added without `checksum_sha256`.

Recommended action:

1. Re-run artifact generation.
2. Avoid manual manifest edits.
3. Re-run readiness checks.

### `artifact_checksums_match_files`

Likely causes:

- Output files changed after manifest generation.
- Artifacts were deleted.
- Manifest and output directory are from different runs.

Recommended action:

1. Re-run artifact generation.
2. Confirm `--artifact-manifest` points to the same `outputs/` directory.
3. Re-run readiness checks.

### `evaluation_run_present`

Likely causes:

- Evaluation registry was not written.
- SQLite persistence failed before saving the evaluation run.
- The stored evaluation record points to a different manifest path.

Recommended action:

1. Re-run artifact generation with `--sqlite-db`.
2. Inspect `outputs/evaluation/runs.jsonl`.
3. Inspect SQLite with `scripts/inspect_production_store.py`.

### `audit_events_present`

Likely causes:

- SQLite persistence was not enabled.
- Audit event insertion failed.
- The database was created by an older run before audit events were implemented.

Recommended action:

1. Re-run artifact generation with `--sqlite-db`.
2. Inspect the store and confirm the required event types exist:
   - `artifact_manifest_saved`
   - `evaluation_run_saved`
   - `phase_outputs_completed`
   - `review_task_created`
   - `review_decision_recorded`, after a reviewer decision is recorded
   - `report_export_decision_recorded`, after report export is attempted
   - `connector_health_recorded`
   - `connector_validation_recorded`

### `review_approval_present`

Likely causes:

- The reviewer decision command was not run.
- The task was rejected instead of approved.
- The decision belongs to another tenant/workspace scope.

Recommended action:

1. Inspect the reviewer queue for the run.
2. Record an approved reviewer decision with `scripts/record_review_decision.py`.
3. Re-run readiness checks.

### `report_export_audit_present`

Likely causes:

- Report export was not attempted after approval.
- Report export was blocked by review, authorization, prompt-injection, or citation-policy gates.
- The export decision audit event belongs to another tenant/workspace scope.

Recommended action:

1. Run `scripts/export_report_from_store.py` after approval.
2. Inspect production audit events for an allowed `report_export_decision_recorded` event.
3. Re-run readiness checks.

### `connector_health_present`

Likely causes:

- SQLite persistence was not enabled.
- The database was created before connector health persistence was implemented.
- The stored connector health record failed or belongs to another tenant/workspace scope.

Recommended action:

1. Re-run artifact generation with `--sqlite-db`.
2. Inspect production audit events for `connector_health_recorded`.
3. Re-run readiness checks.

### `connector_validation_present`

Likely causes:

- SQLite persistence was not enabled.
- The database was created before staged connector validation persistence was implemented.
- The stored replay or live validation record failed or belongs to another tenant/workspace scope.

Recommended action:

1. Re-run artifact generation with `--sqlite-db`.
2. Inspect production audit events for `connector_validation_recorded`.
3. Re-run readiness checks.

### `run_summary_consistent`

Likely causes:

- `outputs/run_summary.json` is missing.
- Run summary and artifact manifest are from different runs.
- Artifact generation was interrupted.
- Manifest was manually edited after summary generation.

Recommended action:

1. Re-run artifact generation.
2. Confirm `outputs/run_summary.json` and `outputs/artifact_manifest.json` have the same run ID, corpus version, index version, artifact count, and source count.
3. Re-run readiness checks.

### `wrong_scope_rejected`

Likely causes:

- Scoped read methods were bypassed or changed.
- Tenant/workspace enforcement regressed.

Recommended action:

1. Run `python -m unittest tests.test_production_storage`.
2. Run `python -m unittest tests.test_check_production_readiness`.
3. Do not treat the run as production-ready until wrong-scope access is rejected.

## Live PubMed Validation

Normal local checks do not call PubMed. To run the gated live test in a configured environment:

```bash
set VYU_RUN_LIVE_PUBMED_TESTS=1
set VYU_NCBI_EMAIL=your-team-email@example.com
set VYU_NCBI_TOOL=vyu-poc
python -m unittest tests.test_pubmed_live_connector
```

Optional:

```bash
set VYU_NCBI_API_KEY=your-ncbi-api-key
```

Live PubMed validation should be run in staging, not as part of normal offline unit tests.

## Connector Health Validation

Replay connector validation can be exercised through the test suite:

```bash
python -m unittest tests.test_connector_health
```

Expected result:

- Command exits `0`.
- PubMed replay validation records status `ok`.
- Failing connector behavior is captured as a failed validation record rather than raising out of the health check.

## Evidence to Retain

For each pilot-style run, retain:

- `outputs/artifact_manifest.json`
- `outputs/run_summary.json`
- `outputs/production.sqlite`
- `outputs/production_backup.json`
- `outputs/evaluation/runs.jsonl`
- `outputs/phase5/governance_audit_record.json`
- Readiness check JSON output
- Persisted `readiness_check_results` records in `outputs/production.sqlite` and restored backups
- Reviewer queue inspection output from `scripts/inspect_review_queue.py`
- Reviewer decision output from `scripts/record_review_decision.py`
- Exported report file, such as `outputs/exported/research_report.md`
- Prompt-injection, citation-policy, and final report-export decision audit events for any report exports performed with production storage
- Incident/recovery drill output from `scripts/run_incident_recovery_drill.py`
- Compliance evidence bundle from `scripts/build_compliance_evidence_bundle.py`
- Compliance attestation JSONL from `scripts/record_compliance_attestation.py`
- Pilot release-decision output from `scripts/build_pilot_release_decision.py`
- Test output from `python -m unittest discover`

## Stop Conditions

Do not proceed to pilot-style review if:

- Readiness status is `fail`.
- Any tenant/workspace scope check fails.
- Any high-risk output lacks an approved human review task.
- Any artifact checksum is missing or mismatched.
- Approved source records are missing.
- Required audit events are missing.
- Backup export or restore fails.
- Required local approvers have not recorded compliance attestations for the reviewed bundle.
- Pilot release decision is not `approved_for_pilot`.
- Tests fail.
- The run includes live sources that are not approved in the source registry.
