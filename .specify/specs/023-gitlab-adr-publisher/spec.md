# Feature Specification: GitLab ADR Publisher

**Document ID:** SPEC-AGENT-ARCH-GAP-023
**Status:** Draft — contingent on Constitution Amendment CA-002 ratification
**Version:** 1.0
**Date:** 2026-05-24
**Parent PRD:** PRD-AGENT-ARCH-001
**Parent Plan Amendment:** PLAN-AMEND-002 (CA-002)
**Constitution Dependency:** §3.1 (amended — knowledge store is GitLab), Principle 6 (restated in GitLab terms)
**Methodology:** Spec Kit `speckit.specify`
**Supersedes:** Spec 004 (Confluence ADR Writer) at v0.2 cutover

---

## Overview

### Context & Problem Being Solved

Constitution Amendment CA-002 replaces Confluence with a corp-internal GitLab repository as the canonical ADR knowledge store. The agent must publish every generated ADR into that repository as a markdown file, preserve the create-only guarantee of Principle 6, and integrate with the operational state store (Postgres) for race-safe ADR identifier assignment.

GitLab as a write target is a new pattern: existing GitLab integration specs (001 webhook ingestion, 007 API scope spike, 012 PR commenter) cover read and comment paths only. This specification defines the publisher's behavior: how it authenticates, how it creates files, how it handles supersession without modifying originals, how it preserves auditability, and how it cooperates with the server-side enforcement triad (branch protection + pre-receive hook + audit ledger).

The Confluence Publisher (Spec 004) is deprecated by CA-002; this spec replaces it as the production ADR publication target. `FilesystemPublisher` remains as the local-dev publisher.

### Why This Feature Matters Now

Three forces converge:

1. **The MVP value loop is closed but offline.** Spec 004's `HttpConfluencePublisher` is a stub. Spec 023 is the production path. Without it, the v0.2 production deployment cannot publish ADRs.
2. **R-23 (new in PLAN-AMEND-002) names this as the canonical ADR write target.** No other publisher implementation is sanctioned for production at v0.2.
3. **The create-only guarantee strengthens** when moved from Confluence (convention) to GitLab (server-side hook). This spec defines how the publisher cooperates with that enforcement without weakening it.

---

## Functional Requirements

### Publication Mechanism

**FR-GAP-001** — The publisher shall publish each ADR as a markdown file in the designated GitLab repository at the path `adrs/{YYYY}/{ADR-ID}.md`, where `{YYYY}` is the four-digit year from the ADR's generation timestamp and `{ADR-ID}` is the full identifier (e.g., `ARCH-ADR-2026-0042`).

**FR-GAP-002** — Publication shall use the GitLab Files API endpoint (`POST /api/v4/projects/:id/repository/files/:file_path`), not local git clone-and-push. The publisher shall not maintain a local working copy of the repository.

**FR-GAP-003** — Each publication shall produce exactly one commit on the repository's protected `main` branch. The commit message format shall be `Publish {ADR-ID} (status: {STATUS})`, where `{STATUS}` is the ADR's canonical R-04 status code.

**FR-GAP-004** — The commit's author shall be a designated GitLab service account (e.g., `agent-architect-bot@<corp>`), distinct from any human developer account.

**FR-GAP-005** — The publisher shall not push to any branch other than `main`. Branch policy is enforced by GitLab repo branch protection; the publisher shall not attempt to circumvent it by creating intermediate branches.

### Authentication & Connection

**FR-GAP-006** — The publisher shall authenticate to GitLab using a Project Access Token retrieved from AWS Secrets Manager at runtime. Tokens shall not appear in any source-tracked file.

**FR-GAP-007** — The publisher shall support a pool of N (default 3, configurable up to 5) service-account tokens. Tokens shall be selected round-robin per publication attempt to spread load across GitLab's per-token rate limits.

**FR-GAP-008** — Each token's GitLab scope shall be limited to `api` and `write_repository` on the designated ADR repository only. Tokens shall not have access to any other GitLab project.

**FR-GAP-009** — Token rotation shall be supported without code change. The publisher shall re-read the secret at process start; rolling restarts pick up new tokens.

**FR-GAP-010** — GitLab connectivity shall use the corp-internal network path only. The publisher shall not require public-internet egress.

### Supersession Pattern (R-01 in GitLab terms)

**FR-GAP-011** — When the agent generates a superseding ADR (`status=SUPERSEDED` on a predecessor), the publisher shall execute supersession as **two file creations**, never as a modification of the predecessor:
1. The new ADR file at `adrs/{YYYY}/{new-ADR-ID}.md`, with a `supersedes: {predecessor-ID}` field in its frontmatter.
2. A sibling notice file at `adrs/{predecessor-YYYY}/{predecessor-ID}.superseded.md` containing only the superseding ADR's identifier, the supersession timestamp, and a link to the new ADR file.

**FR-GAP-012** — The predecessor ADR file itself shall not be read, modified, deleted, or touched in any way during supersession. The publisher shall verify this by computing a SHA-256 hash of the predecessor file before and after the supersession workflow; mismatch is a critical failure.

**FR-GAP-013** — The two files in a supersession (the new ADR and the notice file) shall be created in two separate commits to preserve atomicity at the file level. If the second commit fails after the first succeeds, the publisher shall log a partial-supersession event and retry only the notice file.

### Server-Side Enforcement Cooperation

**FR-GAP-014** — The publisher shall assume the ADR repository has a pre-receive hook that rejects any commit modifying or deleting a file under `adrs/**`. The publisher shall not attempt to bypass, disable, or work around this hook. A 4xx response from GitLab on a modify-attempt is the expected behavior and shall be treated as a programming-error alert, not a transient failure.

**FR-GAP-015** — Before flipping the production-publisher selection to `gitlab` for the first time, a CI gate shall verify the pre-receive hook is active on the target repository by attempting a synthetic modify-commit and asserting it is rejected. The publisher shall not be enabled in production until this gate has passed.

**FR-GAP-016** — Branch protection on `main` shall restrict push access to the agent's service accounts. The publisher shall not assume any human developer can push to `main`; it shall assume only its own service-account tokens have write access.

### Idempotency & Concurrency

**FR-GAP-017** — Each ADR identifier is allocated by the operational state store (per R-20) before the publisher is invoked. The publisher shall accept the identifier as input and not generate or modify it.

**FR-GAP-018** — If the publisher receives an ADR whose target file path already exists in the repository, the publisher shall treat this as a duplicate publication attempt: it shall not create a second commit, shall log a `DUPLICATE_DETECTED` event with the existing file's commit SHA, and shall return the existing commit's URL as the publication location.

**FR-GAP-019** — Concurrent publication attempts for distinct ADRs shall not interfere. The Files API is per-file atomic; the publisher does not require additional locking.

**FR-GAP-020** — On HTTP 409 (file exists) or similar conflict response, the publisher shall first re-check whether the conflict is a legitimate duplicate (same ADR ID, same content hash) — in which case rule FR-GAP-018 applies — or a programming error (different ADR with the same path) — in which case it is a critical failure requiring operator attention.

### Rate Limiting & Retry

**FR-GAP-021** — On HTTP 429 (rate-limited) or HTTP 5xx responses, the publisher shall retry with exponential backoff: initial delay 10 seconds, doubling up to a maximum of 5 minutes per attempt. After 5 total failed attempts, the publication shall be marked failed and a stakeholder notification dispatched.

**FR-GAP-022** — Retry attempts shall use a different token from the pool if available, to avoid concentrating retries on a rate-limited token.

**FR-GAP-023** — The publisher shall record per-token metrics — request count, success rate, last-failure timestamp — to enable operator detection of single-token degradation.

### Audit Ledger Integration

**FR-GAP-024** — Every publication attempt (success, failure, duplicate, conflict) shall be recorded in the operational state store's audit ledger (per §4.4) with: the ADR identifier, the GitLab commit SHA (on success), the HTTP status code, the timestamp, the token identity used, and the outcome classification.

**FR-GAP-025** — A nightly diff job shall compare the audit ledger's success rows for each calendar day against the GitLab repository's `adrs/` directory state. Any mismatch (file in repo without ledger row, or ledger row without file in repo) shall page on-call.

### Failure Modes

**FR-GAP-026** — If the publisher cannot reach GitLab for the duration of the configured retry budget, the publication shall be marked failed without crashing the worker process. The associated SQS message shall return to the queue (via visibility-timeout expiry) for retry by another worker or after recovery.

**FR-GAP-027** — If GitLab returns a 4xx response that is neither 409 (handled per FR-GAP-018/020) nor 429 (handled per FR-GAP-021) — including 401, 403, 422, etc. — the publisher shall not retry. The response shall be logged with full context (status code, error message, ADR ID) and a stakeholder notification dispatched immediately. These are credential or schema problems, not transient failures.

**FR-GAP-028** — Publisher failures shall not block ADR generation. The generator produces a complete ADR; if publication fails, the ADR exists logically in the operational state store with `publication_state=FAILED`, and may be retried via an operator command.

### Observability

**FR-GAP-029** — Every publication operation shall emit a structured log line via the spec-005 observability logger with: operation type, ADR ID, target file path, token identity (anonymized), HTTP status, elapsed time, and outcome.

**FR-GAP-030** — The publisher shall expose Prometheus-compatible metrics (or CloudWatch EMF metrics in the AWS deployment): publication success rate, p50/p95/p99 latency, retry count distribution, rate-limit-hit count, per-token success rate.

---

## User Stories

### Epic: Reliable GitLab ADR Publication

**US-GAP-001** *(P1)*
As **Taylor (Technical Auditor)**, I want every generated ADR to land in the GitLab repository within the 90-second SLA so that the institutional memory captures every architectural decision the agent evaluates, with no silent drops.

**US-GAP-002** *(P1)*
As **Alex (Enterprise Architect)**, I want the GitLab repository's `adrs/` directory to be append-only (server-side enforced) so that I can trust the audit trail without manually auditing for tampering.

**US-GAP-003** *(P1)*
As **Jordan (Senior Developer)**, I want the ADR file for my decision to be visible in GitLab UI within seconds of the agent's evaluation, with native syntax highlighting and a stable URL I can link to in PR descriptions and design docs.

**US-GAP-004** *(P2)*
As **Sam (Engineering Manager)**, I want publication failures to be loud and recoverable — not silent and lossy — so that I know when an ADR didn't land and can drive recovery before audit cycles.

**US-GAP-005** *(P2)*
As **Morgan (DevOps Engineer)**, I want GitLab Project Access Tokens to be rotatable without a code deploy so that I can respond to credential incidents within minutes, not days.

**US-GAP-006** *(P2)*
As **Alex (Enterprise Architect)**, I want supersession to leave the predecessor ADR file byte-identical to its original publication so that the create-only guarantee of Principle 6 is verifiable by anyone with `git log -p` on the repo.

**US-GAP-007** *(P3)*
As **Morgan (DevOps Engineer)**, I want per-token request metrics so that I can detect single-token degradation (revocation, rate-limit pinning) and rotate the affected token before it impacts the SLA.

---

## User Scenarios & Acceptance Criteria

### Scenario GAP-1: Successful First-Time Publication

**Story Reference:** US-GAP-001, US-GAP-003

> **Given** an ADR with identifier `ARCH-ADR-2026-0042` and status `ACCEPTED` has been generated by the ADR Generator
> **When** the publisher invokes `publish_adr(adr)`
> **Then** a new file is created at `adrs/2026/ARCH-ADR-2026-0042.md` on the repo's `main` branch via the GitLab Files API, the commit message reads `Publish ARCH-ADR-2026-0042 (status: ACCEPTED)`, the commit author is the agent's service account, and the publisher returns the commit's web URL as the publication location.

**Verification:**
- File exists at the expected path in `main`
- Commit message matches the required format exactly
- Commit author identity matches the configured service account
- Audit ledger row recorded with `outcome=SUCCESS`
- Elapsed time from `publish_adr()` call to commit visible: < 5 seconds under nominal conditions

---

### Scenario GAP-2: Duplicate Publication Attempt Is Idempotent

**Story Reference:** US-GAP-001

> **Given** `ARCH-ADR-2026-0042` has already been published successfully
> **When** the publisher is invoked again with the same ADR (e.g., due to SQS message redelivery)
> **Then** no second commit is created, the publisher logs a `DUPLICATE_DETECTED` event, the audit ledger records a `DUPLICATE` outcome row, and the publisher returns the existing commit's URL.

**Verification:**
- Exactly one commit exists touching the ADR file
- Two audit ledger rows: first with `SUCCESS`, second with `DUPLICATE`
- No stakeholder notification (duplicates are routine retry artifacts)
- Returned URL is identical between original and duplicate-detected invocations

---

### Scenario GAP-3: Supersession Creates Two Files, Modifies Zero

**Story Reference:** US-GAP-002, US-GAP-006

> **Given** `ARCH-ADR-2026-0007` exists and the agent generates `ARCH-ADR-2026-0042` that supersedes it
> **When** the publisher executes the supersession workflow
> **Then** two new files are created — `adrs/2026/ARCH-ADR-2026-0042.md` containing `supersedes: ARCH-ADR-2026-0007` in its frontmatter, and `adrs/2026/ARCH-ADR-2026-0007.superseded.md` containing the superseding ADR's identifier, timestamp, and link — and the predecessor file `adrs/2026/ARCH-ADR-2026-0007.md` is byte-identical to its original publication.

**Verification:**
- Predecessor file SHA-256 hash matches its hash at original publication
- Two new files exist with the expected content
- Two commits in the repo's history, both authored by the service account
- Audit ledger records both publications with the supersession relationship
- `git log -- adrs/2026/ARCH-ADR-2026-0007.md` shows only the original publication commit, no modifications

---

### Scenario GAP-4: Pre-Receive Hook Rejects a Synthetic Modify-Attempt

**Story Reference:** US-GAP-002, FR-GAP-014, FR-GAP-015

> **Given** the CI gate runs before enabling the GitLab publisher in production
> **When** the gate attempts to push a commit that modifies an existing ADR file under `adrs/**`
> **Then** GitLab's pre-receive hook rejects the push with a 4xx response, the gate marks the verification as passed, and the publisher is permitted to be enabled.

**Verification:**
- Synthetic modify-commit is rejected at push time
- The hook's rejection message is logged
- If the hook is missing or misconfigured, the gate fails and blocks enablement
- Production `AGENT_ARCH_PUBLISHER=gitlab` cannot be set until the gate passes

---

### Scenario GAP-5: GitLab Rate Limit Triggers Token Rotation Retry

**Story Reference:** US-GAP-001, US-GAP-007

> **Given** the publisher's current token receives an HTTP 429 (rate limited) response on a publication attempt
> **When** retry logic engages
> **Then** the next attempt uses a different token from the pool (round-robin), exponential backoff is applied (initial 10s, doubling), and the publication eventually succeeds within the 5-attempt budget.

**Verification:**
- Retry attempts are recorded in the audit ledger with `outcome=RATE_LIMITED` then `outcome=SUCCESS`
- The token used for the successful attempt is distinct from the rate-limited one
- Per-token metrics show the rate-limit hit
- Total elapsed time stays within the 90s end-to-end SLA when at least one alternate token is healthy

---

### Scenario GAP-6: GitLab Unavailable Exhausts Retries; Fails Cleanly

**Story Reference:** US-GAP-004

> **Given** GitLab is unreachable for the duration of the configured retry budget (5 attempts × max 5-minute backoff)
> **When** the publication attempt exhausts retries
> **Then** the publication is marked `FAILED` in the operational state store, the SQS message returns to the queue for retry by another worker, a stakeholder notification is dispatched, and the worker process does not crash.

**Verification:**
- ADR row in the operational state store has `publication_state=FAILED`
- SQS message visibility timeout expires; message is re-deliverable
- Stakeholder notification contains the ADR ID, the elapsed retry budget, and the last error message
- Subsequent successful publication (after GitLab recovery) transitions the row to `publication_state=SUCCESS`

---

### Scenario GAP-7: Audit Ledger and Repo Diverge — Diff Job Alerts

**Story Reference:** US-GAP-002, FR-GAP-025

> **Given** the nightly diff job runs after a day with normal publication activity
> **When** the job compares the audit ledger's `outcome=SUCCESS` rows for the day against the actual `adrs/**/*.md` files newly present in the repo for that day
> **Then** a non-empty diff pages on-call. An empty diff is logged as `LEDGER_REPO_CONSISTENT` and the job exits cleanly.

**Verification:**
- Diff job runs to completion within 5 minutes for a 30-day window
- Discrepancies (file in repo without ledger row, or ledger row without file in repo) are reported with specific identifiers
- An on-call PagerDuty (or equivalent) page is created on non-empty diff
- The diff job itself is observable: success rate, runtime, last-success timestamp

---

## Success Criteria

### Reliability

| Metric | Target |
|---|---|
| Publication success rate (excluding deliberate test failures) | ≥ 99.5% |
| ADRs successfully published within 90 s of generation (P95) | ≥ 95% |
| Silent publication drops (no audit ledger row AND no file in repo) | 0 |

### Integrity

| Metric | Target |
|---|---|
| Modifications to existing ADR files under `adrs/**` after first publication | 0 |
| Predecessor ADR file hashes that match between original publication and post-supersession | 100% |
| Pre-receive hook rejections of synthetic modify-attempts (CI gate) | 100% |

### Observability

| Metric | Target |
|---|---|
| Publication operations with a corresponding spec-005 log entry | 100% |
| Audit ledger rows / repo files daily diff | 0 (empty diff) |
| Per-token metrics emitted with each publication | 100% |

### Operability

| Metric | Target |
|---|---|
| Token rotation completion time (rolling restart) | ≤ 15 minutes |
| Time from GitLab outage start to first stakeholder notification | ≤ retry budget exhaustion + 1 minute |
| Time from operator command to retry a `FAILED` ADR | ≤ 5 minutes |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-GAP-01 | Constitution Amendment CA-002 has been ratified before any implementation work | Without ratification this spec is non-load-bearing |
| A-GAP-02 | The corp-internal GitLab instance is self-managed/Dedicated and supports server-side pre-receive hooks | Without pre-receive hooks, P6 enforcement degrades to push-rules + audit-only; risk profile changes |
| A-GAP-03 | The agent's Fargate workers reach GitLab via the corp internal network (Direct Connect / Transit Gateway / peering); no public-internet path is required | If only public path exists, NAT or egress proxy must be reconsidered |
| A-GAP-04 | GitLab Project Access Tokens are usable as the service-account credential type; corp policy permits 3–5 tokens for token-pool rate-limit spreading | If only personal access tokens are permitted, the pool model needs revision |
| A-GAP-05 | The ADR repository is dedicated to ADRs and contains no other code, documentation, or unrelated content | Mixed-content repo would complicate branch protection and pre-receive hook scoping |
| A-GAP-06 | The operational state store (per CA-002 / R-19) is available before publication; ADR identifiers are pre-assigned | If the store is unavailable, publication is queued at the worker layer, not retried at the publisher layer |
| A-GAP-07 | GitLab's Files API returns deterministic HTTP status codes per the GitLab REST v4 contract; 409 means file-exists, 422 means validation error, etc. | API behavior changes would require updated mapping in FR-GAP-027 |

---

## Out of Scope

The following are explicitly excluded:

1. **Local clone-and-push workflow.** Files API only, per FR-GAP-002. No local working copies on Fargate's ephemeral storage.
2. **Cross-repo ADR publication.** v0.2 ships one shared ADR repo per OQ-AMEND-002-01. Per-project repos are v0.3+ work.
3. **ADR content rendering.** This spec publishes the markdown blob produced by the ADR Generator. Visual rendering (GitLab native MD render, Confluence-style macros) is GitLab's responsibility.
4. **Merge request workflow for ADRs.** ADRs are published directly to `main` via the service account; humans do not author MRs for agent-generated ADRs. Human-authored ADRs (an edge case) are out of scope for this spec.
5. **GitLab issue creation on publication failure.** Stakeholder notifications go via the project's webhook endpoint (per spec 013), not as GitLab issues. Issue automation is v0.3+ consideration.
6. **Confluence dual-write.** Spec 004 is deprecated by CA-002; no dual-write to Confluence is performed.
7. **Branch protection / pre-receive hook configuration.** These are operator-configured GitLab features, not application code. This spec cooperates with them but does not provision them.
8. **Token rotation automation.** Rotation is a manual operator process per FR-GAP-009. Automated rotation is v0.3 consideration.
9. **GitLab Enterprise Edition feature dependencies.** Spec assumes Community Edition features only (Files API, branch protection, pre-receive hook on self-managed). EE-specific push rules are nice-to-have, not required.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-GAP-001 | Should the ADR repository be configured with required-approval merge requests for any future human-authored content (e.g., README updates), separate from the agent's direct-push-to-main path? **[NEEDS CLARIFICATION]** | Affects branch protection policy granularity | Enterprise Architect + GitLab admin |
| OQ-GAP-002 | What is the corp's preferred service-account naming convention for the agent's GitLab tokens? `agent-architect-bot-prod-01..05` vs a different scheme? **[NEEDS CLARIFICATION]** | Affects token provisioning + audit log clarity | DevOps + Enterprise Architect |
| OQ-GAP-003 | How does the publisher behave when the operational state store is available but reports the ADR ID is already in `publication_state=SUCCESS` while the file is absent from GitLab (data integrity violation)? Auto-republish or alert-only? **[NEEDS CLARIFICATION]** | Affects FR-GAP-018 / FR-GAP-025 recovery semantics | Enterprise Architect + Technical Auditor |

---

## Quality Checklist

- [x] No implementation details prescribing libraries or exact API shapes (cooperates with GitLab Files API contract, doesn't restate it)
- [x] All requirements testable and unambiguous
- [x] Success criteria measurable
- [x] All mandatory sections completed
- [x] Maximum 3 [NEEDS CLARIFICATION] markers

---

*Specification prepared following Spec Kit `speckit.specify` methodology. Governed by Project Constitution: Agent Architect v1.0.0 (pending Amendment CA-002). Implementation contingent on PLAN-AMEND-002 Phase 0 ratification. This spec replaces Spec 004 (Confluence ADR Writer) at the v0.2 cutover; deprecation handled via dual-write window per PLAN-AMEND-002 §Phase 3.*
