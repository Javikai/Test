# Production Migration Remaining Work

This README summarizes what is still left to do before Vyu can be treated as a production-grade governed healthcare research platform.

The current repository has a strong local production-shaped foundation: source governance, scoped SQLite storage, audit events, review persistence, reviewer queue adapters, a reviewer queue route runtime, privacy and safety gates, readiness checks, observability, incident/recovery drills, backup/restore, compliance evidence bundles, local approver attestations, and local pilot release-decision evidence.

That foundation is still not a deployed healthcare production system. The remaining work is mostly about replacing local deterministic seams with deployed services, validated production integrations, real operational controls, and expert approvals.

## Current Next Engineering Slice

The next concrete repository increment is:

1. Add a framework-neutral report-export route runtime that maps HTTP-shaped export requests into the existing report-export API adapter.
2. Add deployed persistence for compliance attestation and release-decision records once the deployment surface is selected.

These should keep the current pattern: framework-neutral contracts first, deterministic tests, then optional deployment-framework integration later.

## Major Work Still Left

### 1. Deployment Surface

- Select the first deployment target and API framework.
- Wire existing route runtimes and entry adapters into a real web service.
- Add authentication middleware that maps deployed identity into `Principal`, tenant, workspace, and role claims.
- Add request validation, request IDs, error envelopes, rate limits, and audit correlation IDs.
- Add deployed worker queue/runtime for long-running workflows.

### 2. Production Persistence

- Move beyond local SQLite into production database and object storage choices.
- Add durable tables or storage objects for compliance attestations and pilot release decisions.
- Add production migrations, migration checks, and rollback procedures.
- Add retention, deletion, export, and tenant-scoped data lifecycle jobs.
- Add immutable or append-only audit storage appropriate for compliance review.

### 3. Live Source and Corpus Integration

- Complete staged live validation for PubMed and add broader source connectors such as PMC, ClinicalTrials.gov, and preprint sources.
- Add connector replay fixtures and contract tests for each source.
- Add source freshness monitoring, source quarantine, duplicate detection, retraction/correction handling, and terms-of-use enforcement.
- Replace synthetic-only corpus flows with approved production corpus and index manifests.

### 4. Retrieval and Indexing

- Introduce production lexical/vector indexes with reproducible build manifests.
- Add benchmark datasets beyond the current synthetic golden questions.
- Track retrieval quality gates such as Recall@K, MRR, nDCG, citation precision, retraction exclusion, and evidence freshness.
- Add retrieval failure taxonomy and reviewer-visible retrieval explanations.

### 5. Model Gateway and LLM Controls

- Add a model gateway instead of direct model-provider calls.
- Version prompts, model IDs, tools, settings, and safety policies.
- Add structured output validation for claims, citations, abstentions, uncertainty, and warnings.
- Add model fallback and fail-closed behavior.
- Run prompt-injection, retrieval-poisoning, unsupported-claim, and privacy-leakage tests.

### 6. Evidence Governance v2

- Replace simplified POC trust scoring with clinically reviewed methodology.
- Add formal evidence dimensions such as study design, sample size, population fit, risk of bias, funding source, peer-review status, consistency, directness, and recency.
- Create methodology review and versioning so governance changes are reproducible.
- Add reviewer override reasons, escalation states, and methodology sign-off.

### 7. Human Review UX

- Build reviewer UI for evidence inspection, citation validation, source-quality review, comments, sign-off, overrides, and escalation.
- Add notifications and queue-age monitoring.
- Add user-facing review status, evidence visibility, uncertainty, and scope-boundary messaging.
- Ensure high-risk output export cannot bypass review.

### 8. Security and Privacy Controls

- Add SSO/OIDC or SAML, MFA, least-privilege roles, and break-glass procedures.
- Add encryption in transit and at rest, plus field-level controls for high-risk data if PHI/ePHI enters scope.
- Add production DLP/privacy scanning and formal PHI/ePHI handling approvals.
- Add vulnerability management: dependency scanning, SAST, secret scanning, container scanning, SBOM, and penetration testing.
- Add incident response, breach response, and access-review procedures.

### 9. Operations and Reliability

- Containerize services and define environment separation for local, CI, dev, staging, and production.
- Add infrastructure as code and CI/CD gates.
- Add monitoring for API latency, workflow completion, connector failures, source freshness, retrieval quality, model cost/failures, review queue age, and audit-log health.
- Define RTO/RPO targets and run deployed recovery drills.
- Add release management, rollback, feature flags, and changelog/versioning.

### 10. Validation and Clinical Safety

- Create expert-reviewed validation datasets.
- Add release gates for retrieval quality, answer faithfulness, citation correctness, governance triggers, safety tests, and red-team tests.
- Define adverse-output taxonomy and triage workflow.
- Run controlled pilot validation with expert users before broad availability.
- Add post-release monitoring and periodic revalidation.

### 11. Commercial and Customer Readiness

- Prepare customer-facing documentation for intended use, limitations, evidence methodology, security controls, data handling, and audit exports.
- Prepare vendor/security review evidence, privacy policy, DPA, and BAA readiness if applicable.
- Define support workflows for incidents, evidence disputes, source corrections, model complaints, onboarding, and offboarding.

## Non-Negotiable Before Healthcare Pilot

- Intended-use and forbidden-use policy approved.
- Regulatory review completed.
- Privacy review completed.
- Security threat model reviewed.
- Tenant isolation enforced in deployed services.
- Authentication and authorization deployed.
- Encryption in transit and at rest deployed.
- Audit logs captured for every material action.
- Human review required for high-risk outputs.
- Source provenance and license tracking complete.
- Retrieval and citation quality validated.
- Incident response and rollback tested.
- User-facing limitations documented.

## Useful References

- Full roadmap: `docs/production-grade-migration-plan.md`
- Operator flow: `docs/production/operator-runbook.md`
- Current project usage: `docs/project-overview-and-usage.md`
- Threat model: `docs/production/threat-model.md`
- Reviewer queue route runtime: `docs/production/reviewer-queue-route-runtime.md`
- Compliance evidence bundle: `docs/production/compliance-evidence-bundle.md`
- Pilot release decision: `docs/production/pilot-release-decision.md`
