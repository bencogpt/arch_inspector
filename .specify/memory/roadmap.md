## Roadmap Overview

Agent Architect delivers value in three phases. **Phase 1** establishes the non-negotiable infrastructure: webhook ingestion, async queue, skills library loading, and Confluence publishing. Nothing else can work without these. **Phase 2** delivers the core product loop: trigger classification, evaluation against practices, ADR generation, and violation handling — the features users directly experience. **Phase 3** adds operational maturity: remediation detection, health reporting, override workflows, and audit querying. Each phase produces a shippable increment; Phase 1 alone can be validated against real infrastructure before a single evaluation runs.

All resolutions from the Technical Plan (R-01 through R-18) are encoded in the features below. Critical pre-conditions (ADR mutability, violation taxonomy, status state machine) are treated as foundation work, not assumptions.

---

## Phase 1 — Foundation (P0)

### Webhook Ingestion Gateway
Receives and validates incoming webhook payloads from GitLab and SDD spec events. Performs HMAC signature verification before any processing begins, returns HTTP 202 immediately, and enqueues the raw event — satisfying the Constitution's 30-second webhook constraint and Principle 5's explicit trigger requirement.

**Maps to:** FR-001, FR-002, FR-003, Constitution §3.2 (no synchronous blocking), §3.4 (HMAC verification)

---

### Async Job Queue
Persists trigger events in a Redis-backed queue that survives agent restarts, supports concurrent worker consumption, and enforces the 20-concurrent-evaluation target from NFR-006 (Resolution R-15). Decouples webhook response latency from evaluation latency entirely.

**Maps to:** NFR-002, NFR-006, Constitution §4.2 (event-driven ingestion), FR-031

---

### Skills Library Loader
Loads and validates versioned YAML practice files from `/skills/v{major}/` on a per-evaluation basis against the JSON Schema Draft-07 contract. Exposes the pinned library version to every evaluation so ADRs always record which standards version was applied (Constitution Principle 2).

**Maps to:** FR-006, FR-007, NFR-007, Constitution Principle 2

---

### Confluence ADR Writer
Implements the create-only Confluence REST API v2 integration for publishing ADR pages. Enforces the create-only policy (no `update_page()` on ADR content), handles publication failure with queued retry, and emits structured logs for every write attempt (Constitution Principle 6, Principle 7).

**Maps to:** FR-019, FR-023, Constitution Principle 6, §3.1

---

### Structured Observability Logger
Emits structured JSON logs for every agent operation — trigger received, classification outcome, evaluation start/end, Confluence write attempt, notification dispatch — to stdout for collection by the enterprise logging platform. All logs include timestamp, actor identity, operation type, and outcome (Constitution Principle 7, NFR-004 with 7-year retention default from R-14).

**Maps to:** FR-028, NFR-004, Constitution Principle 7

---

### Secrets & Configuration Bootstrap
Wires HashiCorp Vault (primary) and GitLab CI/CD Secrets (fallback) injection for all API credentials. Loads environment-pinned configuration from `/config/environment.yaml`. No secrets in any Git-tracked file. Required before any external API call can be made.

**Maps to:** Constitution §3.1, §3.2 (secrets management), §3.4

---

### Spike — GitLab API Scope Validation
Validate that `write_discussions` scope is achievable and acceptable within the organization's GitLab governance. The Constitution lists only `read_api` and `read_repository`; posting advisory and blocking comments requires `write_discussions`. This spike produces ADR-TECH-001 and a Guild sign-off decision before any comment-writing code is built.

**Maps to:** Constitution §3.4, §2 Principle 4, Analysis A-04 (P4-C flag)

---

## Phase 2 — Core Value (P1)

### Trigger Classifier
Applies the deterministic high-impact ruleset (HIR-001 through HIR-005, Resolution R-07) and Claude Code signal list (CC-001 through CC-003, Resolution R-06) to classify each queued event as `HIGH_IMPACT`, `ROUTINE`, or `AMBIGUOUS`. Emits `TRIGGER_AMBIGUOUS` events and requests human classification via GitLab comment when classification cannot be determined. Routine events are logged and discarded without evaluation.

**Maps to:** FR-002, FR-003, FR-004, FR-005, Constitution Principle 5

---

### Compliance Evaluation Engine
Stateless, per-evaluation engine that passes structured decision context (never raw source code, per R-05) and loaded skills library content to Claude via `temperature=0` prompts with a JSON output schema. Produces a `ComplianceResult` containing per-practice outcomes (`SATISFIED`, `VIOLATED`, `NOT_APPLICABLE`), severity (`CRITICAL`, `MAJOR`, `MINOR` per R-03), deviation descriptions, and verbatim citations from the triggering artifact. Each evaluation is fully self-contained.

**Maps to:** FR-008, FR-009, FR-010, FR-011, NFR-003 (R-12), Constitution Principle 1, §3.1

---

### ADR Generator
Populates the enterprise ADR template from `EvaluationResult` and `TriggerEvent` data. Assigns collision-free identifiers using the `{SPACE_KEY}-ADR-{YYYY}-{SEQ:04d}` schema with Confluence-backed optimistic locking (R-11). Assigns ADR status from the canonical state machine (R-04): `ACCEPTED`, `VIOLATION_PENDING`, or `BLOCKED`. Includes Violation Notice sections for all violation severities and compliance confirmation statements for clean evaluations.

**Maps to:** FR-012, FR-013, FR-014, FR-015, FR-016, FR-017, FR-018

---

### Violation Register
Creates and maintains a structured Confluence page that records every detected violation with its practice ID, domain, severity, associated ADR ID, and current status (`OPEN`, `OPEN_BLOCKED`, `RESOLVED`, `OVERRIDDEN`). Satisfies the Constitution's constraint that only Confluence may receive agent writes (R-10). Supports the query dimensions required by FR-029.

**Maps to:** FR-026, FR-027, FR-029, NFR-005, Constitution §3.2

---

### GitLab PR Commenter
Posts `[Agent Architect — Review]`-labeled comments on originating PRs. Advisory comments for `MAJOR`/`MINOR` violations, blocking comments (merge-blocking annotation) for `CRITICAL` violations. Uses the validated `write_discussions` scope from the Spike. Comment format is deterministic and machine-parseable for downstream override detection.

**Maps to:** FR-024, Constitution Principle 3, Principle 4

---

### Stakeholder Notifier
Dispatches notifications on ADR publication and violation detection via GitLab PR comment (always, when PR is the trigger) and a configurable per-project webhook endpoint for external channels (Slack, Teams, etc.). Single retry on HTTP 5xx; failure logged but non-blocking to ADR publication (R-09).

**Maps to:** FR-022, FR-024, US-007

---

### End-to-End Evaluation Pipeline Integration
Wires Webhook Ingestion → Queue → Classifier → Evaluation Engine → ADR Generator → Confluence Writer → Notifier into a single testable pipeline. Validates the 90-second SLA (R-02) from trigger classification to Confluence publication under nominal conditions. This is the moment the product delivers its first complete value loop.

**Maps to:** NFR-001, Constitution §1 "Success Looks Like"

---

### Spike — Claude API Resilience Characterization
Measure Anthropic API p95 latency and rate-limit behavior under the expected 20-concurrent-evaluation load (NFR-006). Determine whether `temperature=0` evaluations are stable enough to satisfy NFR-003's determinism requirement for compliance assessments. Output informs queue worker concurrency settings and retry parameters for FR-031.

**Maps to:** NFR-003, NFR-006, FR-031, Resolution R-18

---

## Phase 3 — Growth (P2–P3)

### Critical Violation Override Handler
Monitors GitLab PR comments and blocked ADR draft pages in Confluence for the structured `[AGENT-ARCH-OVERRIDE]` command (R-13). Validates commenter membership in `agent-architect-architects` GitLab group. On valid override: publishes ADR with status `ACCEPTED_OVERRIDE`, embeds override metadata (authority, timestamp, justification) in the ADR, and updates violation register to `OVERRIDDEN`.

**Maps to:** FR-025, US-010, Constitution Principle 3

---

### Remediation Detector
On `PR_PUSH` webhook events for PRs with existing `VIOLATION_PENDING` or `BLOCKED` ADRs, re-triggers the full evaluation pipeline on the updated artifact (R-08). When previously-violated practices now pass, marks violations `RESOLVED` in the register and publishes a supersession ADR per the R-01 supersession pattern. Notifies stakeholders of remediation.

**Maps to:** FR-027, US-012, Scenario 5, Resolution R-01

---

### ADR Supersession Publisher
Implements the R-01 supersession pattern: creates a new ADR page referencing the original via `supersedes: [ADR-ID]`, appends a supersession notice as a Confluence child page on the original (never editing the original body), and transitions the original ADR's logical status to `SUPERSEDED` in the violation register. Enforces the create-only constraint for the original page.

**Maps to:** FR-019 (revised), Constitution Principle 6, Resolution R-01

---

### Confluence Page Hierarchy Manager
Configures and enforces the per-project ADR page hierarchy in Confluence (FR-020) — by project, domain, date, or status — driven by `/config/projects/{project-id}.yaml`. Ensures newly published ADRs land in the correct parent page without manual Confluence administration.

**Maps to:** FR-020, US-005

---

### Architectural Health Reporter
Generates periodic summary reports of violation trends, compliance rates by domain, and unresolved `CRITICAL` violations. Publishes reports as Confluence pages in a designated reporting space. Delivery frequency is configurable per project. Report content is defined by FR-030 minimum fields.

**Maps to:** FR-030, US-013

---

### Violation Register Query Interface
Exposes the Confluence-backed violation register as a queryable interface for authorized users, supporting filters by time range, domain, severity, project, and status (FR-029). In v1, this is a structured Confluence page with documented filter conventions; a lightweight API wrapper is a v2 consideration.

**Maps to:** FR-029, US-011

---

### Skills Library CI Validator
CI gate (`scripts/validate_skills_library.py`) that runs on every merge request touching `/skills/`. Validates all YAML files against the JSON Schema Draft-07 contract, verifies semantic version bump is present, and blocks merge on schema violations. Prevents malformed practices from reaching the evaluation engine.

**Maps to:** FR-006, FR-007, NFR-007, Constitution Principle 2

---

### Spike — SDD Spec Trigger Schema Definition
Define the canonical file path pattern and required YAML fields (specifically `decision-type: architectural`) that constitute a valid SDD spec trigger event. Produce the detection rule for FR-001 that makes it testable (closing Analysis A-19). Output is a versioned trigger schema that the Trigger Classifier consumes.

**Maps to:** FR-001, Constitution Principle 5, Analysis A-19

---

### Spike — Confluence Violation Register Query Performance
Validate that a Confluence structured-table page can satisfy the query dimensions in FR-029 (time range, domain, severity, project, status) at the scale of 12 months of violation history across 10+ projects. If Confluence tables are insufficient, produce a scoped proposal for a Constitution amendment permitting a read-optimized secondary store.

**Maps to:** FR-029, NFR-006, Resolution R-10, Analysis A-14

---

## Feature Table

| Priority | Type | Feature | Description |
|----------|------|---------|-------------|
| p0 | feature | Webhook Ingestion Gateway | HMAC-verified ingestion of GitLab and SDD events; returns HTTP 202 immediately and enqueues raw event payload. |
| p0 | feature | Async Job Queue | Redis-backed persistent queue decoupling webhook response from evaluation; supports 20 concurrent workers. |
| p0 | feature | Skills Library Loader | Per-evaluation YAML load from versioned `/skills/` directory with JSON Schema validation and version pinning. |
| p0 | feature | Confluence ADR Writer | Create-only Confluence REST v2 integration with retry-on-failure queuing and full write-operation logging. |
| p0 | feature | Structured Observability Logger | JSON-structured logging of every agent operation to stdout with timestamp, actor, operation type, and outcome. |
| p0 | feature | Secrets & Configuration Bootstrap | Vault and GitLab CI/CD Secrets injection for all credentials; environment YAML loading; zero Git-tracked secrets. |
| p0 | spike | GitLab API Scope Validation | Research and obtain Guild sign-off on `write_discussions` scope requirement for comment posting; produce ADR-TECH-001. |
| p1 | feature | Trigger Classifier | Deterministic high-impact vs. routine vs. ambiguous classification using closed rulesets HIR-001–005 and CC-001–003. |
| p1 | feature | Compliance Evaluation Engine | Stateless Claude-powered assessment at `temperature=0` producing structured per-practice outcomes with citations. |
| p1 | feature | ADR Generator | Template population, collision-free ID assignment, and canonical status assignment from evaluation results. |
| p1 | feature | Violation Register | Confluence-backed structured record of all violations with status tracking and queryable fields. |
| p1 | feature | GitLab PR Commenter | Advisory and blocking `[Agent Architect — Review]` comments on originating PRs based on violation severity. |
| p1 | feature | Stakeholder Notifier | GitLab comment and configurable webhook notification on ADR publication and violation detection. |
| p1 | feature | End-to-End Evaluation Pipeline Integration | Wired pipeline from trigger to Confluence publication with 90-second SLA validation under nominal load. |
| p1 | spike | Claude API Resilience Characterization | Measure p95 latency and rate-limit behavior at 20-concurrent-evaluation load; validate `temperature=0` determinism. |
| p2 | feature | Critical Violation Override Handler | Structured GitLab comment processing for architect overrides; publishes `ACCEPTED_OVERRIDE` ADR with embedded metadata. |
| p2 | feature | Remediation Detector | Re-evaluation on PR push for PRs with open violations; triggers supersession ADR on practice compliance recovery. |
| p2 | feature | ADR Supersession Publisher | Creates superseding ADR and appends child-page notice on original without editing original ADR body. |
| p2 | feature | Confluence Page Hierarchy Manager | Configures per-project ADR page placement in Confluence driven by project configuration YAML. |
| p2 | feature | Architectural Health Reporter | Periodic violation trend and compliance rate reports published to Confluence on configurable schedule. |
| p2 | feature | Violation Register Query Interface | Structured Confluence query interface for violation register filtered by time, domain, severity, project, and status. |
| p2 | feature | Skills Library CI Validator | CI merge gate validating all skill YAML against schema and enforcing semantic version bump on changes. |
| p3 | spike | SDD Spec Trigger Schema Definition | Define canonical file path pattern and required YAML fields for testable SDD spec trigger detection. |
| p3 | spike | Confluence Violation Register Query Performance | Validate Confluence table scalability for FR-029 query dimensions at 12-month, 10-project scale. |

---

## Machine-readable feature list

```json:features
[
  {
    "name": "Webhook Ingestion Gateway",
    "description": "HMAC-verified ingestion of GitLab and SDD webhook payloads that returns HTTP 202 immediately and enqueues the raw event, satisfying the 30-second webhook constraint and ensuring no trigger is processed without signature validation.",
    "type": "feature",
    "priority": "p0"
  },
  {
    "name": "Async Job Queue",
    "description": "Redis-backed persistent job queue that decouples webhook response latency from evaluation processing and supports a minimum of 20 concurrent evaluation workers without SLA degradation.",
    "type": "feature",
    "priority": "p0"
  },
  {
    "name": "Skills Library Loader",
    "description": "Per-evaluation loader that reads versioned YAML practice files from the pinned major-version skills directory, validates them against JSON Schema Draft-07, and exposes the library version to every evaluation for ADR attribution.",
    "type": "feature",
    "priority": "p0"
  },
  {
    "name": "Confluence ADR Writer",
    "description": "Create-only Confluence REST API v2 integration for ADR page publication that enforces the no-edit-on-ADR-body constraint, queues and retries on service unavailability, and logs every write attempt with outcome.",
    "type": "feature",
    "priority": "p0"
  },
  {
    "name": "Structured Observability Logger",
    "description": "JSON-structured logger emitting every agent operation to stdout with timestamp, actor identity, operation type, and outcome for collection by the enterprise logging platform with a 7-year retention default.",
    "type": "feature",
    "priority": "p0"
  },
  {
    "name": "Secrets & Configuration Bootstrap",
    "description": "Vault-primary and GitLab CI/CD Secrets fallback injection for all API credentials with environment YAML loading, ensuring zero secrets appear in any Git-tracked file before any external API call is made.",
    "type": "feature",
    "priority": "p0"
  },
  {
    "name": "GitLab API Scope Validation",
    "description": "Research spike to validate that write_discussions scope is achievable under organizational GitLab governance and obtain Enterprise Architecture Guild sign-off, producing ADR-TECH-001 before any comment-writing code is built.",
    "type": "spike",
    "priority": "p0"
  },
  {
    "name": "Trigger Classifier",
    "description": "Deterministic classifier that applies the closed high-impact ruleset (HIR-001 through HIR-005) and Claude Code signal list (CC-001 through CC-003) to classify queued events as HIGH_IMPACT, ROUTINE, or AMBIGUOUS, emitting TRIGGER_AMBIGUOUS events for human resolution.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "Compliance Evaluation Engine",
    "description": "Stateless per-evaluation Claude API wrapper using temperature=0 and a structured JSON output schema to produce per-practice compliance outcomes with CRITICAL/MAJOR/MINOR severity, deviation descriptions, and verbatim citations from decision context only.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "ADR Generator",
    "description": "Template population engine that produces complete enterprise ADRs with collision-free identifiers, canonical status assignment from the defined state machine, Violation Notice sections for all violation severities, and compliance confirmation statements for clean evaluations.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "Violation Register",
    "description": "Confluence-backed structured record of all detected violations with per-entry status tracking (OPEN, OPEN_BLOCKED, RESOLVED, OVERRIDDEN) and queryable fields covering domain, severity, project, and associated ADR ID.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "GitLab PR Commenter",
    "description": "Posts clearly labeled advisory and merge-blocking Agent Architect comments on originating PRs based on violation severity tier, using the validated write_discussions scope and a deterministic machine-parseable comment format.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "Stakeholder Notifier",
    "description": "Dispatches ADR publication and violation notifications via GitLab PR comment and a configurable per-project webhook endpoint, with a single retry on failure and non-blocking behavior relative to ADR publication.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "End-to-End Evaluation Pipeline Integration",
    "description": "Wired integration of all Phase 1 and Phase 2 components into a single testable pipeline validated against the 90-second trigger-to-publication SLA under nominal 20-concurrent-evaluation load.",
    "type": "feature",
    "priority": "p1"
  },
  {
    "name": "Claude API Resilience Characterization",
    "description": "Research spike measuring Anthropic API p95 latency and rate-limit behavior at target concurrency and validating temperature=0 determinism for compliance assessments, producing queue worker concurrency settings and retry parameters.",
    "type": "spike",
    "priority": "p1"
  },
  {
    "name": "Critical Violation Override Handler",
    "description": "Processes structured [AGENT-ARCH-OVERRIDE] GitLab comments from authorized architect group members to unblock BLOCKED ADRs, publishing them with ACCEPTED_OVERRIDE status and embedded override metadata, and updating the violation register to OVERRIDDEN.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "Remediation Detector",
    "description": "Re-triggers full evaluation on PR push events for PRs with open violations, marks resolved practices as RESOLVED in the violation register, and initiates supersession ADR publication when a previously-violated practice now passes.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "ADR Supersession Publisher",
    "description": "Creates a new superseding ADR page with a supersedes reference and appends a supersession notice as a Confluence child page on the original ADR, enforcing the create-only constraint by never modifying the original page body.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "Confluence Page Hierarchy Manager",
    "description": "Configures and enforces per-project ADR page placement within Confluence parent hierarchies driven by project configuration YAML, ensuring ADRs land in the correct location without manual Confluence administration.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "Architectural Health Reporter",
    "description": "Generates periodic violation trend and domain compliance rate reports published as Confluence pages on a configurable schedule, covering unresolved CRITICAL violations and compliance rates across all five practice domains.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "Violation Register Query Interface",
    "description": "Structured query interface over the Confluence-backed violation register supporting filters by time range, domain, severity, project, and status for authorized users, enabling engineering managers and auditors to track open architectural debt.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "Skills Library CI Validator",
    "description": "CI merge gate script that validates all skill YAML files against JSON Schema Draft-07 and enforces a semantic version bump on every change, preventing malformed or unversioned practices from reaching the evaluation engine.",
    "type": "feature",
    "priority": "p2"
  },
  {
    "name": "SDD Spec Trigger Schema Definition",
    "description": "Research spike defining the canonical file path pattern and required YAML fields that constitute a detectable SDD spec creation event, producing a versioned trigger schema that makes FR-001 testable and Constitution Principle 5 compliant.",
    "type": "spike",
    "priority": "p3"
  },
  {
    "name": "Confluence Violation Register Query Performance",
    "description": "Research spike validating that a Confluence structured-table page can satisfy all FR-029 query dimensions at 12-month, 10-project scale, and producing a scoped Constitution amendment proposal if a secondary store is needed.",
    "type": "spike",
    "priority": "p3"
  }
]
```