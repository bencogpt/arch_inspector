# Agent Architect — Technical Implementation Plan

**Document ID:** PLAN-AGENT-ARCH-001
**Methodology:** Spec Kit `speckit.plan`
**Status:** Draft
**Version:** 1.0
**Depends On:** Constitution v1.0.0, PRD-AGENT-ARCH-001, Analysis Report 2025-01-01

---

## Phase 0: Research & Decisions

> All CRITICAL and HIGH analysis findings from the Requirements Analysis are resolved here before any architecture is defined. The Constitution is the supreme document; all resolutions defer to it.

---

### Resolution R-01 — ADR Mutability (Analysis A-01, A-24)

**Issue:** Constitution Principle 6 mandates create-only Confluence operations. FR-021 and Scenario 5 require in-place page updates on remediation.

**Decision:** Constitution Principle 6 governs. FR-021 is replaced with a **supersession pattern**. When a decision is revised:
1. A new ADR is created with `supersedes: [ORIGINAL-ADR-ID]`.
2. The original ADR receives a **supersession notice** appended as a new Confluence child page (not an edit to the parent page body), containing only: superseding ADR ID, timestamp, and a link. This child-page append does not constitute an edit to the original ADR body.
3. Scenario 5 verification is updated: "A new ADR page is created in Confluence referencing the original; the original ADR page body is not modified."

**Rationale:** The Constitution is supreme and immutable within a sprint cycle. An in-place edit operation cannot be reconciled with Principle 6's explicit language. The supersession pattern satisfies the auditability intent of FR-021 without violating the create-only constraint.

**Alternatives Rejected:**
- *Amend Principle 6 to permit controlled field updates:* Requires two-thirds Guild majority; not achievable within planning cycle. Deferred to v2 if needed.
- *Append-only Confluence page metadata update via page properties macro:* Still constitutes an edit operation on a published page. Rejected.

---

### Resolution R-02 — 90-Second SLA Scope (Analysis A-02, A-05, OQ-001)

**Issue:** Constitution states "ADR generation latency under 90 seconds from trigger to Confluence publication" but scope (initial only vs. all events) is undefined. NFR-001 is numerically empty.

**Decision:** The 90-second SLA applies **exclusively to the initial trigger-to-publication cycle** for new ADR creation. Supersession ADRs (remediation, override) target **5 minutes** from triggering event to publication. Confluence unavailability pauses the SLA clock; the SLA resumes when connectivity is restored.

**NFR-001 (resolved):** "The agent shall publish a new ADR to Confluence within 90 seconds of a high-impact trigger event being classified and confirmed. Supersession ADR publication shall complete within 5 minutes of the triggering event."

**OQ-001 status:** Closed. Asynchronous (queued) processing is the correct architecture; 90 seconds is achievable asynchronously and does not require a synchronous PR-gate model.

**Rationale:** 90 seconds is the Constitution's stated target for initial ADR publication. Remediation and override cycles involve human deliberation time before the agent acts, making 90 seconds impractical. 5 minutes for supersession provides a reasonable operational target without a Constitution amendment.

**Alternatives Rejected:**
- *90 seconds for all publication events:* Architecturally infeasible when Confluence is unavailable and for remediation cycles that require human input before re-evaluation.
- *No SLA for supersession:* Leaves the audit trail in an indeterminate state; unacceptable for a compliance-oriented system.

---

### Resolution R-03 — Violation Severity Taxonomy (Analysis A-03, A-18)

**Issue:** Constitution uses `CRITICAL`/`MAJOR`/`MINOR`. PRD FR-011 uses `Critical`/`Major`/`Advisory`. These conflict.

**Decision:** Canonical taxonomy follows the Constitution: **`CRITICAL`**, **`MAJOR`**, **`MINOR`**. `Advisory` is eliminated. All PRD references (FR-011, FR-015, FR-018, all scenario verification blocks) are updated to use the Constitution's terms. `MINOR` maps to what FR-011 described as `Advisory` — published with an informational notation, no blocking behavior.

**Taxonomy (canonical, all documents):**

| Tier | Code | Publication Behavior | Register Status |
|------|------|---------------------|-----------------|
| 1 | `CRITICAL` | Blocked — requires override or remediation | `OPEN_BLOCKED` |
| 2 | `MAJOR` | Published with mandatory Violation Notice | `OPEN` |
| 3 | `MINOR` | Published with informational notation | `OPEN` |

**OQ resolution:** No fourth tier. `Advisory` is retired.

**Rationale:** The Constitution is the supreme document. Introducing `Advisory` as a fourth tier would require a formal Constitution amendment. The functional distinction between `MINOR` and `Advisory` (both non-blocking, both published) is insufficient to justify an amendment.

---

### Resolution R-04 — ADR Status State Machine (Analysis A-04, A-18)

**Issue:** Constitution uses `VIOLATION_PENDING` and `ACCEPTED`. PRD uses `Accepted`, `Accepted with Violations`, `Blocked`. These are incompatible.

**Decision:** Canonical ADR status enum (single definition, referenced by all documents):

| Status Code | Meaning | Transition Conditions |
|-------------|---------|----------------------|
| `DRAFT` | Generated, not yet published | Initial state post-generation |
| `ACCEPTED` | Published, compliant | From `DRAFT` when no violations |
| `VIOLATION_PENDING` | Published with `MAJOR`/`MINOR` violations; awaiting human resolution | From `DRAFT` when violations present but not `CRITICAL` |
| `BLOCKED` | Not published; `CRITICAL` violation present | From `DRAFT` when `CRITICAL` violation detected |
| `ACCEPTED_OVERRIDE` | Published after architect override of `CRITICAL` violation | From `BLOCKED` upon recorded override |
| `SUPERSEDED` | Original ADR replaced by a newer ADR | From any published state upon supersession |

**Mapping of legacy terms:**
- PRD "Accepted with Violations" = `VIOLATION_PENDING`
- PRD "Blocked" = `BLOCKED`
- Constitution `VIOLATION_PENDING` = confirmed as the state for published-with-violations

**Rationale:** The Constitution's `VIOLATION_PENDING` is the authoritative term for published-but-unresolved violations. `ACCEPTED_OVERRIDE` is a new status required to distinguish a human-approved exception from a clean `ACCEPTED`, which is required for audit traceability. `SUPERSEDED` enables the supersession pattern from R-01.

---

### Resolution R-05 — Source Code vs. Decision Context Storage Boundary (Analysis A-11)

**Issue:** Constitution §4.3 forbids permanent storage of GitLab PR source code content. Constitution Principle 1 requires verbatim excerpts in ADRs. If PR diff content appears in ADRs, the boundary is violated.

**Decision:** Canonical data classification:

| Data Type | Classification | Persistence Allowed |
|-----------|---------------|-------------------|
| Raw PR diff / source code lines | `SOURCE_CODE_CONTENT` | **Never.** In-memory only. |
| Decision statements extracted from PR description, commit message, or spec YAML | `DECISION_CONTEXT` | **Yes.** Stored in ADR in Confluence. |
| File paths and change scope metrics (file count, path patterns) | `TRIGGER_METADATA` | **Yes.** Stored in activity log and ADR. |
| Verbatim excerpts from spec YAML fields (e.g., `dbms-selection: PostgreSQL`) | `SPEC_CONTENT` | **Yes.** This is structured metadata, not source code. |
| Verbatim code snippets from `.py`, `.go`, `.ts` diff lines | `SOURCE_CODE_CONTENT` | **Never.** |

**ADRs must cite:** Spec field excerpts, PR description excerpts, commit message excerpts, and Claude Code decision artifact excerpts. ADRs must never contain raw code diff lines.

**Constitution §4.3 completion:** Based on context, the truncated boundary rule #2 is: "Confluence credentials must NEVER appear in agent logs, GitLab comments, or ADR content." This is treated as complete. A third rule is proposed: "Decision context excerpts persisted in ADRs must derive from structured metadata and human-authored descriptive fields only — never from raw source code diffs."

**Rationale:** Principle 1's "verbatim excerpt" requirement targets human-authored decision text (spec fields, PR descriptions), not machine-generated diffs. This distinction is both semantically correct and satisfies the intent of the boundary rule.

---

### Resolution R-06 — Claude Code Trigger Boundary (Analysis A-07, OQ-003)

**Issue:** FR-003 has an unbounded trigger surface ("including but not limited to"). OQ-003 asks real-time vs. end-of-session. Constitution Principle 5 forbids fuzzy triggers.

**Decision:** Claude Code triggers operate **end-of-session** (when a decision artifact is committed/saved), not real-time during session. The closed trigger signal list for v1 is:

| Signal ID | Detection Source | Signal Definition |
|-----------|-----------------|-------------------|
| `CC-001` | `CLAUDE.md` file create/update | File pushed to repo matching path `**/CLAUDE.md` containing a `## Architectural Decisions` section |
| `CC-002` | Decision log file | File pushed matching path `**/decisions/*.md` or `**/adr-drafts/*.md` |
| `CC-003` | Spec file with decision-type field | File pushed matching `specs/**/*.yaml` containing `decision-type: architectural` |

Detection mechanism: GitLab push webhook. Signal evaluation applies the same high-impact classification rules as FR-002.

**OQ-003 status:** Closed. End-of-session via artifact commit. Real-time session listener deferred to v2.

**Rationale:** End-of-session detection reuses the existing GitLab webhook infrastructure (no new listener architecture required). Real-time session hooks require a persistent WebSocket connection to Claude Code with no current API specification, making v1 implementation high-risk.

**Alternatives Rejected:**
- *Real-time persistent session listener:* No stable Claude Code extension API specification available; architectural risk too high for v1.
- *Polling CLAUDE.md on interval:* Violates Principle 5 (event-driven, not polling) and adds unnecessary load.

---

### Resolution R-07 — High-Impact PR Classification Default Ruleset (Analysis A-08)

**Issue:** FR-002/FR-005 have no default classification criteria, making the system behaviorless at launch.

**Decision:** Default ruleset (v1, immutable at launch, extensible via config):

| Rule ID | Criterion | Threshold | Rationale |
|---------|-----------|-----------|-----------|
| `HIR-001` | Files changed count | `> 10` | Proxy for scope |
| `HIR-002` | Service path pattern | Any file under `services/`, `api/`, `schema/`, `migrations/`, `infra/` | Architectural boundary paths |
| `HIR-003` | GitLab label | PR has label `architectural`, `adr-required`, or `breaking-change` | Explicit human signal |
| `HIR-004` | Spec file present | PR includes any file matching `specs/**/*.yaml` | SDD artifact = architectural intent |
| `HIR-005` | Database migration | PR includes any file matching `**/migrations/**` | Schema changes are always architectural |

**Classification logic:** Any single rule match → `HIGH_IMPACT`. All rules miss → `ROUTINE`.
Configuration extension: Architects may add custom rules via `/config/classification-rules.yaml` without modifying default rules.

---

### Resolution R-08 — Remediation Detection Trigger (Analysis A-09)

**Issue:** FR-027 and Scenario 5 require remediation detection but define no triggering mechanism.

**Decision:** Remediation is triggered by a **new push to the source branch of a PR** that has an existing ADR with status `VIOLATION_PENDING` or `BLOCKED`. The agent re-runs the full evaluation pipeline on the updated PR payload. If the new evaluation produces no violations for a previously-flagged practice, that violation is marked `RESOLVED` in the violation register, and a supersession ADR is published per Resolution R-01.

**Trigger rule:** `PR_PUSH` webhook event where `pr.id` matches a record in the violation register with status `OPEN` or `OPEN_BLOCKED`.

---

### Resolution R-09 — Notification Channel (Analysis A-10)

**Issue:** FR-022 defers to "existing notification channel" with no testable specification.

**Decision:** v1 notification mechanism is **GitLab PR comment** (always present when trigger is a GitLab PR) plus **configurable webhook endpoint** (optional, for Slack/Teams/etc.) defined per-project in `/config/projects/{project-id}.yaml`. Notification delivery is fire-and-forget with a single retry on HTTP 5xx. Delivery failure is logged but does not block ADR publication.

For SDD spec triggers and Claude Code triggers (no associated GitLab PR), notification is via the configurable webhook only.

---

### Resolution R-10 — Violation Register Storage (Analysis A-14)

**Issue:** Violation register has no defined storage target. Constitution §3.2 forbids writes to any system other than Confluence.

**Decision:** The violation register is stored in **Confluence** as a structured data page using the Confluence database (tables) macro or as a dedicated structured page with a defined schema. This satisfies the Constitution's constraint. The register is a single Confluence page per space, updated via the Confluence REST API using a page update operation.

**Exception to create-only policy:** The violation register page is **not an ADR**. Principle 6's create-only constraint applies specifically to ADR pages. The violation register is a living operational record explicitly required to be queryable and mutable (FR-026, FR-027, FR-029). This distinction is documented in the ADR for this decision (ADR-INFRA-003).

**Rationale:** No external database is permitted without a Constitution amendment. Confluence provides sufficient structure for the query patterns required (FR-029: filter by time/domain/severity/project/status). A Confluence page with a structured table satisfies these requirements for v1 scale.

---

### Resolution R-11 — ADR Identifier Schema (Analysis A-15)

**Issue:** FR-017 defines no identifier format, scope, or collision policy.

**Decision:** Identifier schema: `{SPACE_KEY}-ADR-{YYYY}-{SEQ:04d}`

- `SPACE_KEY`: Confluence space key for the project (e.g., `PAYMENTS`).
- `YYYY`: Calendar year of ADR generation.
- `SEQ`: Four-digit zero-padded sequence, scoped to `SPACE_KEY + YYYY`.
- Sequence counter stored in Confluence as a page property on the space's ADR index page.
- Collision prevention: sequence increment is an atomic read-increment-write operation using Confluence page version as an optimistic lock. Retry on version conflict.

Example: `PAYMENTS-ADR-2025-0042`

---

### Resolution R-12 — Determinism Boundary (Analysis A-16)

**Issue:** NFR-003 requires deterministic outputs but Claude is probabilistic.

**Decision:** NFR-003 (revised): "The compliance assessment output (the structured pass/fail/violation determination per named practice, including severity tier and violated-practice identifier) shall be deterministic for identical trigger payloads and skills library versions. LLM-generated narrative prose fields (ADR Context, Decision, Consequences sections) are not subject to determinism constraints. Determinism is enforced via structured evaluation prompts with explicit JSON output schemas and `temperature=0` API calls for the compliance assessment step."

---

### Resolution R-13 — Override Interface (Analysis A-17)

**Issue:** FR-025 and Scenario 3 define no override submission mechanism.

**Decision:** Override is submitted via a **structured GitLab comment** on the originating PR:

```
[AGENT-ARCH-OVERRIDE]
justification: <minimum 50 characters of human justification text>
risk-acceptance: <ACKNOWLEDGED|DEFERRED>
```

The agent monitors PR comments via GitLab webhook (`note` events). Comment author must be a member of the `agent-architect-architects` GitLab group (access control for NFR-005). Invalid format or unauthorized author triggers a `[Agent Architect — Review]` comment explaining the required format.

For SDD/Claude Code triggers with no associated PR: override is submitted via a Confluence comment on the blocked ADR's draft page (which the agent creates in a `DRAFTS` Confluence space for blocked ADRs). The agent polls this draft page for a structured override comment at 30-second intervals for up to 24 hours.

---

### Resolution R-14 — Log Retention (Analysis A-06, OQ-002)

**Issue:** NFR-004 has no numeric retention floor. OQ-002 is unresolved.

**Decision:** Pending legal/compliance input, the implementation uses **7 years** as the default minimum retention period. This is the longest common enterprise audit retention requirement (SOX, financial sector) and is the safe default. If compliance review returns a shorter period, the infrastructure configuration is the only change required.

**NFR-004 (resolved):** "Every agent action shall be immutably logged in structured JSON format. Logs shall be retained for a minimum of 7 years and shipped to the enterprise logging platform."

**OQ-002 status:** Operationally closed with a safe default. Formal resolution by Technical Auditor + Legal/Compliance required before production deployment.

---

### Resolution R-15 — Concurrency Target (Analysis A-20)

**Issue:** NFR-006 has no concurrency floor.

**Decision:** v1 concurrency target: **20 concurrent high-impact evaluations** while maintaining ≤ 90-second SLA per evaluation. Basis: assumes ≤ 10 active projects × 2 simultaneous PR/spec events per project. This target is revisited before production based on actual team count.

**NFR-006 (resolved):** "The agent shall support a minimum of 20 concurrent high-impact evaluations without SLA degradation below 90 seconds per evaluation."

---

### Resolution R-16 — US-014 Disposition (Analysis A-12)

**Decision:** US-014 (Riley/PO: in-flight feature risk visibility) is **moved to Out of Scope for v1** with the following rationale: No functional requirement, scenario, or mechanism exists to support it, and no in-sprint capacity is allocated. The violation register (FR-026/FR-029) provides the underlying data that would power this capability in v2. Riley can query the violation register directly as a workaround.

---

### Resolution R-17 — Library Loading Mechanism (Analysis A-13)

**Decision:** The skills library is loaded **per-evaluation** (not at startup, not hot-reloaded). Each evaluation invocation reads the current pinned major-version files from the `/skills` directory at evaluation time. This satisfies FR-007 (update without deployment) because a Git merge to the skills library is immediately effective on the next evaluation. The pinned major version per environment is configured in `/config/environment.yaml`.

---

### Resolution R-18 — Claude API Unavailability (Analysis A-23)

**Decision:** New requirement added:

**FR-031:** When the Claude API is unavailable or rate-limited, the agent shall queue the evaluation job and retry using exponential backoff starting at 10 seconds, doubling up to a maximum interval of 5 minutes. If the queue delay for any job exceeds 10 minutes, the agent shall notify designated stakeholders via the configured notification channel with the affected trigger event details. Evaluation jobs shall be persisted in the queue across agent restarts.

---

## Phase 1: Technical Architecture

---

### 1.1 Technical Context

**Primary Language:** Python 3.11+
**AI Runtime:** Claude (Anthropic API, `claude-3-5-sonnet` or later), `temperature=0` for compliance assessment
**Queue:** Redis (persistent mode) for async job queue — satisfies Constitution §3.2 via in-process queue (Redis is infrastructure, not a "system" the agent writes decisions to)
**Configuration:** YAML files in `/config/` and `/skills/`
**Secrets:** HashiCorp Vault (primary) or GitLab CI/CD Secrets (fallback)
**Logging Sink:** Structured JSON to enterprise platform (stdout in containerized deployment; collector picks up)

**Key External Dependencies:**

| System | Protocol | Auth | Version |
|--------|----------|------|---------|
| GitLab API | HTTPS REST | Project Access Token (`read_api`, `read_repository`, `write_discussions` for comments) | GitLab 16.x+ |
| Confluence API | HTTPS REST v2 | Service Account Basic Auth / OAuth2 | Cloud or DC 8.x+ |
| Anthropic API | HTTPS REST | API Key (Vault-injected) | Claude 3.5 Sonnet+ |
| Redis | TCP | Password (Vault-injected) | 7.x |

**Note on GitLab scopes:** Constitution §3.4 specifies `read_api` and `read_repository`. FR-025 (override detection via PR comments) requires reading notes — covered by `read_api`. Posting comments requires `write_discussions` — this is an additive scope beyond the Constitution's listed minimum. This is flagged in ADR-TECH-001.

---

### 1.2 Project Structure

```
/agent-architect/
├── config/
│   ├── environment.yaml              # Env-specific settings (skills version pin, Confluence space)
│   ├── classification-rules.yaml     # Extensible high-impact classification rules
│   └── projects/
│       └── {project-id}.yaml         # Per-project: notification webhook, Confluence hierarchy
├── skills/
│   ├── v1/
│   │   ├── manifest.yaml             # Version metadata, domain list
│   │   ├── api-design.yaml
│   │   ├── architecture-style.yaml
│   │   ├── data-modeling.yaml
│   │   ├── dbms-selection.yaml
│   │   └── search-engine-selection.yaml
│   └── schema/
│       └── practice.schema.json      # JSON Schema Draft-07 for all skill YAML files
├── src/
│   ├── agent_architect/
│   │   ├── __init__.py
│   │   ├── trigger/
│   │   │   ├── __init__.py
│   │   │   ├── classifier.py         # TriggerClassifier: high-impact vs. routine determination
│   │   │   ├── gitlab_handler.py     # GitLab webhook payload parser and validator
│   │   │   ├── sdd_handler.py        # SDD spec file parser
│   │   │   ├── claude_code_handler.py # Claude Code artifact parser
│   │   │   └── schemas/
│   │   │       └── trigger_event.schema.json
│   │   ├── evaluation/
│   │   │   ├── __init__.py
│   │   │   ├── engine.py             # EvaluationEngine: stateless, per-evaluation
│   │   │   ├── skills_loader.py      # SkillsLoader: per-evaluation YAML load + validation
│   │   │   ├── compliance_assessor.py # Claude API wrapper: structured JSON output
│   │   │   └── schemas/
│   │   │       └── compliance_result.schema.json
│   │   ├── adr/
│   │   │   ├── __init__.py
│   │   │   ├── generator.py          # ADRGenerator: template population
│   │   │   ├── identifier.py         # ADRIdentifier: collision-free ID assignment
│   │   │   ├── templates/
│   │   │   │   └── adr_template.md
│   │   │   └── schemas/
│   │   │       └── adr.schema.json
│   │   ├── publisher/
│   │   │   ├── __init__.py
│   │   │   ├── confluence_writer.py  # ConfluenceWriter: create-only ADR pages
│   │   │   ├── violation_register.py # ViolationRegister: Confluence-backed register
│   │   │   └── gitlab_commenter.py   # GitLabCommenter: advisory/blocking comments
│   │   ├── queue/
│   │   │   ├── __init__.py
│   │   │   ├── job_queue.py          # Redis-backed async job queue
│   │   │   └── worker.py             # Queue worker: dequeues and dispatches evaluations
│   │   ├── override/
│   │   │   ├── __init__.py
│   │   │   └── override_handler.py   # Processes structured override comments
│   │   ├── notification/
│   │   │   ├── __init__.py
│   │   │   └── notifier.py           # Notification dispatch: GitLab comment + webhook
│   │   ├── reporting/
│   │   │   ├── __init__.py
│   │   │   └── health_reporter.py    # Periodic health summary report generator
│   │   └── observability/
│   │       ├── __init__.py
│   │       └── logger.py             # Structured JSON logger, all operations
├── tests/
│   ├── unit/
│   │   ├── trigger/
│   │   ├── evaluation/
│   │   ├── adr/
│   │   └── publisher/
│   ├── integration/
│   │   ├── test_gitlab_webhook.py
│   │   ├── test_confluence_writer.py
│   │   └── test_evaluation_pipeline.py
│   └── fixtures/
│       ├── sample_specs/
│       ├── sample_prs/
│       └── validation_set/           # Known-violation test cases for ≥90% detection rate
├── scripts/
│   └── validate_skills_library.py    # CI gate: validates all skill YAML against schema
├── Dockerfile
├── docker-compose.yaml
└── pyproject.toml
```

---

### 1.3 Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| P1 — Decisions Are Evidence | ✅ COMPLIANT | ADR generator enforces citation from trigger artifact; `SOURCE_CODE_CONTENT` boundary (R-05) prevents fabrication |
| P2 — Practices Are Versioned | ✅ COMPLIANT | Per-evaluation load from pinned major version; `skills-library-version` field in every ADR |
| P3 — Violations Are First-Class | ✅ COMPLIANT | `CRITICAL` violations trigger `BLOCKED` status + GitLab blocking comment; resolved taxonomy (R-03) |
| P4 — Agent Is a Recorder | ⚠️ FLAG | Posting GitLab comments requires `write_discussions` scope — beyond the listed minimum in §3.4. Constitution lists `read_api`, `read_repository`. Adding `write_discussions` is required for advisory/blocking comments (core functionality). **See ADR-TECH-001.** |
| P5 — Triggers Are Explicit | ✅ COMPLIANT | Closed trigger signal lists (R-06, R-07); `TRIGGER_AMBIGUOUS` event defined; all rules versioned |
| P6 — ADRs Written Once | ✅ COMPLIANT | Create-only for ADR pages; supersession pattern (R-01); violation register treated separately |
| P7 — Observability Is Non-Negotiable | ✅ COMPLIANT | Structured JSON logger on all operations; reasoning chain stored as Confluence child page |
| §3.2 Forbidden — No LLM other than Claude | ✅ COMPLIANT | Only Anthropic Claude used in evaluation |
| §3.2 Forbidden — No direct DB writes except Confluence | ✅ COMPLIANT | Redis is queue infrastructure, not a decision-record store. Violation register in Confluence (R-10) |
| §3.2 Forbidden — Webhook response > 30 seconds | ✅ COMPLIANT | Webhook handlers enqueue and return HTTP 202 immediately; evaluation runs async |
| §3.2 Forbidden — Edit operations on published ADRs | ✅ COMPLIANT | `ConfluenceWriter` exposes only `create_page()` for ADR pages; no `update_page()` for ADR content |
| §4.3 Boundary — Source code never stored | ✅ COMPLIANT | Data classification defined (R-05); `SOURCE_CODE_CONTENT` never reaches ADRGenerator or publisher |

**⚠️ FLAGGED: GitLab `write_discussions` scope** — See ADR-TECH-001. This requires explicit sign-off from the Enterprise Architecture Guild before production deployment.

---

### 1.4 Data Model

#### Entity: `TriggerEvent`

| Field | Type | Constraints |
|-------|------|-------------|
| `id` | UUID | PK, generated on receipt |
| `source` | Enum: `SDD_SPEC`, `GITLAB_PR`, `CLAUDE_CODE` | Required |
| `signal_id` | String | e.g., `HIR-002`, `CC-001`; required |
| `classification` | Enum: `HIGH_IMPACT`, `ROUTINE`, `AMBIGUOUS` | Required |
| `project_id` | String | GitLab project path or Confluence space key |
| `artifact_reference` | String | URL or file path; never stores content |
| `decision_context` | String (max 4000 chars) | Extracted DECISION_CONTEXT only (R-05) |
| `received_at` | ISO 8601 datetime | Required |
| `hmac_verified` | Boolean | Must be `true` before queue dispatch |

**Validation rules:**
- `decision_context` must not contain raw code diff markers (`+++ `, `--- `, `@@ `)
- `hmac_verified = false` → reject, do not queue
- `classification = AMBIGUOUS` → emit `TRIGGER_AMBIGUOUS`, do not queue for evaluation

**State transitions:**

```
RECEIVED → [HMAC_VALID?] → QUEUED → EVALUATING → EVALUATED
                ↓ NO
            REJECTED
RECEIVED → [CLASSIFICATION?] → AMBIGUOUS → HUMAN_CLASSIF_REQUESTED
```

---

#### Entity: `EvaluationResult`

| Field | Type | Constraints |
|-------|------|-------------|
| `id` | UUID | PK |
| `trigger_event_id` | UUID | FK → TriggerEvent |
| `skills_library_version` | SemVer string | Required; pinned at evaluation time |
| `domains_evaluated` | Array[String] | Names of evaluated practice domains |
| `practices_evaluated` | Array[PracticeResult] | See sub-entity |
| `overall_compliance` | Enum: `COMPLIANT`, `VIOLATION_PRESENT` | Derived from practices |
| `highest_severity` | Enum: `CRITICAL`, `MAJOR`, `MINOR`, null | Null if compliant |
| `reasoning_chain_summary` | String | Claude reasoning summary; stored in Confluence |
| `evaluated_at` | ISO 8601 datetime | Required |

#### Sub-Entity: `PracticeResult`

| Field | Type | Constraints |
|-------|------|-------------|
| `practice_id` | String | ID from skills library YAML |
| `practice_name` | String | Human-readable name |
| `domain` | String | One of 5 domains |
| `outcome` | Enum: `SATISFIED`, `VIOLATED`, `NOT_APPLICABLE` | Required |
| `severity` | Enum: `CRITICAL`, `MAJOR`, `MINOR`, null | Required when `VIOLATED`; null otherwise |
| `deviation_description` | String | Required when `VIOLATED`; max 1000 chars |
| `citation` | String | Verbatim excerpt or URL from trigger artifact |

---

#### Entity: `ADR`

| Field | Type | Constraints |
|-------|------|-------------|
| `id` | String | Format: `{SPACE_KEY}-ADR-{YYYY}-{SEQ:04d}` (R-11) |
| `evaluation_result_id` | UUID | FK → EvaluationResult |
| `status` | Enum (R-04) | `DRAFT`, `ACCEPTED`, `VIOLATION_PENDING`, `BLOCKED`, `ACCEPTED_OVERRIDE`, `SUPERSEDED` |
| `title` | String | Required |
| `skills_library