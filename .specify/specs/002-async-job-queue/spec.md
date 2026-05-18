# Feature Specification: Async Job Queue for Evaluation Decoupling

**Feature ID:** FEAT-AGENT-ARCH-003
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect receives trigger events from three sources — SDD spec creation, GitLab pull requests, and Claude Code sessions. Each trigger source operates on strict response timing constraints: a GitLab webhook that does not receive an acknowledgment within seconds is retried or dropped, and a Claude Code session waiting synchronously for an evaluation result blocks the developer's active workflow.

Architectural evaluation is not instantaneous. It involves parsing the triggering artifact, loading and applying the versioned skills library across multiple domains, generating a complete ADR, and publishing to Confluence. This processing window cannot be completed within the acknowledgment window expected by the trigger sources.

Without a buffer between event reception and evaluation processing, the system faces two failure modes: silent event loss (webhook timeout causes the trigger to be dropped entirely) or developer-blocking latency (the evaluation pipeline holds the webhook connection open, degrading both developer experience and upstream system stability). The project constitution explicitly prohibits synchronous webhook processing exceeding 30 seconds.

This feature establishes the durable intermediary layer that allows every trigger event to be immediately acknowledged, reliably persisted, and processed asynchronously — decoupled from the trigger source's timing requirements.

### Why This Feature Matters Now

This is not an optimization — it is a prerequisite. Without this capability, the entire evaluation pipeline is architecturally unsound against the constitution's forbidden patterns. Every other Agent Architect feature depends on the guarantee that trigger events are never dropped, that concurrent high-impact decisions across multiple projects are processed independently without contention, and that evaluation failures produce retryable jobs rather than silent losses.

The requirement to support a minimum of 20 concurrent evaluation workers without SLA degradation is a direct response to the enterprise-scale reality: during peak development periods (sprint finales, release windows), multiple high-impact decisions occur simultaneously across multiple teams. A serial processing model cannot meet the latency and coverage success criteria defined in the PRD (≥ 90% of high-impact PRs evaluated within the defined latency window; ≥ 95% of high-impact specs with a corresponding ADR).

---

## Functional Requirements

### Job Ingestion

**FR-QUEUE-001** — The job queue shall accept and durably persist a trigger event within 5 seconds of receipt, regardless of current queue depth or worker availability.

**FR-QUEUE-002** — Upon successful persistence of a trigger event, the queue shall return an immediate acknowledgment to the trigger source containing a unique job identifier. This acknowledgment shall not depend on evaluation completion.

**FR-QUEUE-003** — The job queue shall accept trigger events from all three trigger sources (SDD Spec, GitLab PR, Claude Code session) using a common event envelope structure, preserving the source-specific payload intact.

**FR-QUEUE-004** — Each persisted job shall contain, at minimum: a unique job identifier, the trigger source type, the raw trigger payload, the timestamp of receipt, the current skills-library version, and the initial job status.

**FR-QUEUE-005** — The job queue shall validate the structural integrity of every inbound trigger payload before persistence. Payloads that fail structural validation shall be rejected with a descriptive error returned to the caller and logged; they shall not enter the queue.

**FR-QUEUE-006** — The job queue shall support job priority levels: `HIGH` (Critical violation risk, as classified at ingestion by configurable rules), `STANDARD` (all other high-impact triggers), and `DEFERRED` (ambiguous triggers awaiting human classification). `HIGH` priority jobs shall be dispatched to available workers before `STANDARD` jobs in the same queue state.

### Worker Concurrency & Dispatch

**FR-QUEUE-007** — The job queue shall support a minimum of 20 simultaneous evaluation workers processing distinct jobs concurrently without SLA degradation in evaluation quality or completion time.

**FR-QUEUE-008** — Worker slots shall be allocated per job, not per trigger source. A surge in GitLab PR events shall not starve SDD Spec jobs of worker capacity.

**FR-QUEUE-009** — A job dispatched to a worker shall be invisible to other workers for the duration of processing. If the worker does not complete or heartbeat within the configured visibility window, the job shall automatically return to the queue for reprocessing.

**FR-QUEUE-010** — The maximum number of concurrent workers shall be configurable by an authorized operator without system redeployment.

**FR-QUEUE-011** — Workers shall be horizontally scalable: adding worker capacity shall require no changes to the queue configuration or job structure.

### Failure Handling & Retry

**FR-QUEUE-012** — A job that fails during evaluation processing shall be automatically retried. The retry schedule shall use exponential backoff with a configurable maximum number of attempts before a job is moved to the dead-letter queue.

**FR-QUEUE-013** — The dead-letter queue shall be a durable, separate partition of the job queue where failed jobs are held for operator inspection and manual reprocessing. Jobs in the dead-letter queue shall never be automatically discarded.

**FR-QUEUE-014** — The system shall distinguish between transient failures (e.g., downstream service temporarily unavailable) and permanent failures (e.g., structurally invalid payload that passed initial validation but failed during evaluation). Permanent failures shall not be retried; they shall be moved directly to the dead-letter queue with a failure classification.

**FR-QUEUE-015** — An authorized operator shall be able to manually requeue any job from the dead-letter queue after the underlying cause is resolved, without requiring job reconstruction.

**FR-QUEUE-016** — When a job is moved to the dead-letter queue, the system shall notify the responsible architect and engineering manager via the configured notification channel, including the job identifier, trigger source, and failure summary.

### Idempotency & Duplicate Prevention

**FR-QUEUE-017** — The job queue shall deduplicate inbound trigger events. A trigger event with an identical source identifier (e.g., the same GitLab PR webhook event ID) received more than once within the configured deduplication window shall result in only one persisted job.

**FR-QUEUE-018** — Duplicate event detection shall be based on the source-provided event identity, not on payload content comparison. Two distinct events that happen to have the same payload content shall be treated as separate jobs.

**FR-QUEUE-019** — Deduplication records shall be retained for a configurable window sufficient to cover the retry behavior of each trigger source.

### Job Lifecycle & Status

**FR-QUEUE-020** — Every job shall transition through a defined set of statuses: `RECEIVED` → `QUEUED` → `DISPATCHED` → `PROCESSING` → (`COMPLETED` | `FAILED` | `DEAD`). No other status transitions shall be permitted.

**FR-QUEUE-021** — Every status transition shall be recorded with a timestamp and, where applicable, the worker identity responsible for the transition.

**FR-QUEUE-022** — Authorized users shall be able to query the current status of any job by its job identifier at any point in the job lifecycle.

**FR-QUEUE-023** — Completed jobs shall be retained in queryable storage for a minimum period aligned with the enterprise audit log retention policy defined in response to PRD Open Question OQ-002. Until that question is resolved, the default retention period is 90 days.

### Observability & Operations

**FR-QUEUE-024** — The job queue shall expose real-time operational metrics including: current queue depth by priority level, number of active workers, job processing rate (jobs completed per minute), dead-letter queue depth, and average job age (time from `RECEIVED` to `PROCESSING`).

**FR-QUEUE-025** — An alert shall be raised to the responsible operator when the dead-letter queue depth exceeds a configurable threshold, or when the average job age exceeds the evaluation SLA window.

**FR-QUEUE-026** — Every job event (ingestion, dispatch, retry, failure, completion) shall emit a structured log entry containing the job identifier, event type, timestamp, and relevant contextual data. These logs shall feed the enterprise logging platform referenced in the project constitution.

**FR-QUEUE-027** — The job queue shall support a drain mode: when activated by an authorized operator, no new jobs are dispatched to workers, in-flight jobs are allowed to complete, and the system reaches a clean stop state. This enables maintenance operations without job loss.

---

## User Stories

### Epic: Reliable Trigger Ingestion

**US-QUEUE-001** *(P1)*
As **Morgan (DevOps Engineer)**, I want GitLab webhook events to receive an immediate acknowledgment from Agent Architect so that GitLab does not retry or drop trigger events due to processing latency.

**US-QUEUE-002** *(P1)*
As **Alex (Enterprise Architect)**, I want every high-impact trigger event to be durably persisted the moment it arrives so that no architectural decision escapes evaluation due to a system hiccup or processing delay.

**US-QUEUE-003** *(P2)*
As **Morgan (DevOps Engineer)**, I want duplicate trigger events (caused by webhook retries from GitLab) to be automatically deduplicated so that a single PR does not generate multiple ADRs.

### Epic: Concurrent Evaluation at Scale

**US-QUEUE-004** *(P1)*
As **Alex (Enterprise Architect)**, I want multiple high-impact decisions across different projects to be evaluated simultaneously so that a surge in activity during a sprint finale does not delay feedback beyond the acceptable window.

**US-QUEUE-005** *(P2)*
As **Sam (Engineering Manager)**, I want critical-risk decisions to be evaluated before standard ones when workers are contested so that the most dangerous violations surface fastest.

**US-QUEUE-006** *(P2)*
As **Morgan (DevOps Engineer)**, I want to increase the number of evaluation workers without redeploying the agent so that capacity can be adjusted to match team activity patterns.

### Epic: Failure Recovery

**US-QUEUE-007** *(P1)*
As **Alex (Enterprise Architect)**, I want failed evaluation jobs to be automatically retried so that transient infrastructure issues do not result in permanently unevaluated decisions.

**US-QUEUE-008** *(P1)*
As **Morgan (DevOps Engineer)**, I want jobs that exhaust all retry attempts to land in a dead-letter queue that I can inspect and manually reprocess so that no trigger event is silently discarded.

**US-QUEUE-009** *(P2)*
As **Sam (Engineering Manager)**, I want to be notified when a job enters the dead-letter queue so that I am aware of evaluation failures that may represent unreviewed architectural decisions for my team.

**US-QUEUE-010** *(P2)*
As **Morgan (DevOps Engineer)**, I want to put the job queue into a drain mode during planned maintenance so that in-flight evaluations complete cleanly and no jobs are lost during the maintenance window.

### Epic: Visibility & Audit

**US-QUEUE-011** *(P2)*
As **Taylor (Technical Auditor)**, I want every job's lifecycle — from receipt to completion or failure — to be logged with timestamps so that I can demonstrate that no high-impact decision escaped evaluation due to a processing failure.

**US-QUEUE-012** *(P2)*
As **Morgan (DevOps Engineer)**, I want real-time visibility into queue depth, worker utilization, and dead-letter queue size so that I can detect and respond to processing bottlenecks before they breach the evaluation SLA.

**US-QUEUE-013** *(P3)*
As **Alex (Enterprise Architect)**, I want completed job records retained for the enterprise audit retention period so that I can reconstruct the evaluation history for any past architectural decision during an audit.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Webhook Acknowledged Before Evaluation Completes

**Story Reference:** US-QUEUE-001, US-QUEUE-002

> **Given** a GitLab webhook fires for a newly opened high-impact pull request
> **When** the job queue receives the webhook payload
> **Then** the queue persists the job durably, assigns it a unique job identifier, and returns an acknowledgment response to GitLab — all before any evaluation processing begins.

**Verification:**
- The GitLab webhook receives a success response within the configured acknowledgment window (independent of evaluation duration)
- A job record with status `QUEUED` exists in the job store immediately after acknowledgment
- The job record contains the complete original webhook payload, job identifier, receipt timestamp, and skills-library version
- No evaluation activity has begun at the time the acknowledgment is sent

---

### Scenario 2: Twenty Concurrent Jobs Processed Within SLA

**Story Reference:** US-QUEUE-004, US-QUEUE-007

> **Given** 20 high-impact trigger events arrive within the same 60-second window across 5 different projects
> **When** the job queue dispatches these jobs to the worker pool
> **Then** all 20 jobs are dispatched to distinct workers simultaneously, each evaluation proceeds independently, and all 20 evaluations complete within the defined SLA window without any job waiting in queue behind another.

**Verification:**
- At peak concurrency, 20 workers are simultaneously in `PROCESSING` status on distinct jobs
- No job remains in `QUEUED` status while a worker slot is available
- Each job's evaluation result is independent (no cross-job state contamination)
- All 20 jobs reach `COMPLETED` status within the SLA window measured from their individual `RECEIVED` timestamp
- Evaluation quality (skills library application, ADR completeness) is identical to single-job processing

---

### Scenario 3: Duplicate Webhook Event Deduplicated

**Story Reference:** US-QUEUE-003

> **Given** a GitLab webhook event for a specific PR is delivered twice (due to GitLab's automatic retry behavior) within the deduplication window
> **When** the second delivery arrives at the job queue
> **Then** the queue detects the duplicate using the source event identifier, rejects the second delivery without creating a second job, and returns an acknowledgment to GitLab to prevent further retries.

**Verification:**
- Exactly one job record exists for the triggering PR event after both webhook deliveries
- The second delivery receives an acknowledgment (not an error) from the queue
- A deduplication event is recorded in the structured log with both event identifiers
- The single resulting ADR in Confluence is not duplicated

---

### Scenario 4: Transient Failure Triggers Retry and Succeeds

**Story Reference:** US-QUEUE-007, US-QUEUE-009

> **Given** a job is dispatched to a worker that encounters a transient failure (e.g., the Confluence API is momentarily unavailable during ADR publication)
> **When** the failure occurs during processing
> **Then** the job status transitions to `FAILED` for that attempt, the job is returned to the queue, and it is redispatched after the first backoff interval. On the subsequent attempt, the Confluence API is available and the job completes successfully.

**Verification:**
- The job status log shows a `DISPATCHED` → `FAILED` → `QUEUED` → `DISPATCHED` → `COMPLETED` sequence with timestamps
- The backoff interval between the first and second dispatch is within the configured retry schedule
- The final ADR in Confluence reflects the content of the original trigger, not a partially-processed state
- No duplicate ADR is created across the two processing attempts (idempotency holds)
- Sam (Engineering Manager) is NOT notified for a transient failure that self-resolves before the dead-letter threshold

---

### Scenario 5: Job Exhausts Retries and Enters Dead-Letter Queue

**Story Reference:** US-QUEUE-008, US-QUEUE-009

> **Given** a job repeatedly fails across all configured retry attempts due to a persistent upstream failure
> **When** the final retry attempt fails
> **Then** the job transitions to `DEAD` status and is moved to the dead-letter queue. The responsible architect and engineering manager are notified. The job is retained in the dead-letter queue indefinitely for manual inspection.

**Verification:**
- Job status is `DEAD` after exhausting configured retry count
- Job appears in the dead-letter queue query interface with full history of all attempt timestamps and failure reasons
- Notification is sent to Alex and Sam containing the job identifier, trigger source details, and failure summary
- The job does not disappear from the dead-letter queue without explicit operator action
- The originating PR or spec has no ADR in Confluence (documenting that evaluation did not complete)

> **Given** the operator resolves the underlying cause and manually requeues the dead-letter job
> **When** the job is requeued
> **Then** it re-enters the queue with `QUEUED` status, is dispatched to an available worker, and completes the evaluation, producing the ADR in Confluence.

**Verification:**
- Job status transitions from `DEAD` → `QUEUED` → `DISPATCHED` → `COMPLETED`
- ADR is created in Confluence with the timestamp of actual completion, not the original receipt time
- The job's full retry history (including dead-letter period) is preserved in the job record

---

### Scenario 6: HIGH Priority Job Dispatched Before STANDARD Job

**Story Reference:** US-QUEUE-005

> **Given** the worker pool has one available slot, and the queue contains one `STANDARD` priority job (enqueued first) and one `HIGH` priority job (enqueued second)
> **When** the available worker is assigned its next job
> **Then** the worker receives the `HIGH` priority job despite the `STANDARD` job having been enqueued earlier.

**Verification:**
- The `HIGH` priority job's `DISPATCHED` timestamp precedes the `STANDARD` job's `DISPATCHED` timestamp
- The `STANDARD` job is dispatched to the next available worker without starvation
- Priority ordering does not affect the completeness or correctness of either evaluation

---

### Scenario 7: Drain Mode Completes In-Flight Jobs Cleanly

**Story Reference:** US-QUEUE-010

> **Given** 3 jobs are in `PROCESSING` status and 5 jobs are in `QUEUED` status when an operator activates drain mode
> **When** drain mode is active
> **Then** the 3 in-flight jobs are allowed to complete without interruption, no new jobs are dispatched to workers from the queue, and the system reports a clean-drained state once all in-flight jobs finish.

**Verification:**
- All 3 in-flight jobs reach `COMPLETED` (or `FAILED` if they encounter errors) status
- None of the 5 queued jobs is dispatched during drain mode
- The 5 queued jobs remain in `QUEUED` status and are available for dispatch once drain mode is deactivated
- No job data is lost during the drain operation
- The system reports `DRAINED` state only after all in-flight processing is complete

---

### Scenario 8: Queue Depth Alert Fires Before SLA Breach

**Story Reference:** US-QUEUE-012, FR-QUEUE-025

> **Given** the evaluation SLA window is configured and the queue depth alert threshold is set at 80% of the theoretical maximum throughput
> **When** the queue depth exceeds the alert threshold and the average job age approaches the SLA window
> **Then** an alert is raised to the responsible operator before any job actually breaches the SLA.

**Verification:**
- Alert is raised while jobs are still within their SLA window (pre-breach, not post-breach)
- Alert contains the current queue depth, average job age, and number of active workers
- No job that was in queue at alert time reaches `COMPLETED` with an elapsed time exceeding the SLA window after the operator increases worker capacity

---

## Success Criteria

### Reliability & Durability

| Metric | Target |
|---|---|
| Trigger events durably persisted within 5 seconds of receipt | 100% |
| Trigger events lost due to processing failures or timeouts | 0 |
| Jobs in dead-letter queue that are silently discarded without operator action | 0 |
| Webhook acknowledgment rate within the GitLab-required response window | 100% |

### Concurrency & Throughput

| Metric | Target |
|---|---|
| Maximum simultaneous evaluation jobs processed without SLA degradation | ≥ 20 |
| Evaluation SLA compliance rate (% of jobs completing within SLA window) during peak load (20 concurrent jobs) | ≥ 90% |
| Reduction in SLA compliance rate under peak load vs. single-job baseline | ≤ 5 percentage points |

### Failure Recovery

| Metric | Target |
|---|---|
| Transient failures that self-resolve via retry without reaching dead-letter queue | ≥ 80% of transient failure incidents |
| Time from dead-letter placement to operator notification | ≤ 5 minutes |
| Successful reprocessing rate for manually requeued dead-letter jobs (after cause resolution) | ≥ 95% |

### Duplicate Prevention

| Metric | Target |
|---|---|
| Duplicate ADRs created from webhook retry events for the same source event | 0 |
| Legitimate distinct events incorrectly deduplicated (deduplication false positives) | 0 |

### Observability

| Metric | Target |
|---|---|
| Job lifecycle events that are missing a structured log entry | 0 |
| Time for an operator to determine the current status and full history of any job by identifier | ≤ 60 seconds |
| Operational metrics (queue depth, worker count, job rate) available with a freshness lag | ≤ 30 seconds |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-QUEUE-01 | The enterprise infrastructure supports a persistent, durable messaging or job queue service; teams are not expected to build queue persistence from scratch | Without durable persistence infrastructure, the queue's durability guarantees must be engineered at the application layer, extending delivery |
| A-QUEUE-02 | "20 concurrent workers without SLA degradation" represents the minimum viable capacity at launch; actual peak demand may require more workers, but the system can scale beyond 20 by adding capacity with no architectural changes | If 20 is also the maximum (hard ceiling), the architecture must explicitly document that constraint and the SLA implications |
| A-QUEUE-03 | Worker visibility timeout (the window after which an unacknowledged in-flight job is returned to queue) is set to the configured evaluation SLA window plus a safety buffer; the exact value is subject to OQ-001 resolution | If evaluation regularly takes longer than the visibility timeout, jobs will be double-processed; idempotency requirements (FR-QUEUE-017 through FR-QUEUE-019) are critical mitigations |
| A-QUEUE-04 | HIGH priority classification at ingestion uses the same configurable rule set defined in PRD FR-005 (impact classification); no separate priority classification logic is introduced | If priority classification rules diverge from impact classification rules, two rule sets must be maintained in sync |
| A-QUEUE-05 | Dead-letter queue retention is indefinite until operator action; the enterprise logging platform referenced in the constitution provides the time-bounded audit retention separately from job queue storage | If the job queue is also expected to be the primary audit store, retention policy must align with OQ-002 resolution |
| A-QUEUE-06 | "SLA degradation" is defined as any increase in average job completion time exceeding 5 percentage points relative to single-job baseline performance under 20-worker concurrent load | If no baseline performance measurement exists at feature launch, this metric cannot be validated until baseline is established |
| A-QUEUE-07 | Each evaluation worker operates as a stateless processing unit; worker identity in job logs is a unique identifier for traceability, not a persistent named entity | If workers require persistent state or named identity for business logic (not just logging), this assumption must be revisited |

---

## Out of Scope

The following are explicitly excluded from this feature specification:

1. **Queue implementation technology selection** — This feature defines the behavior and guarantees of the job queue, not the specific technology used to implement it. Technology selection is an architectural decision subject to Agent Architect's own evaluation process.
2. **Evaluation logic itself** — This feature covers the ingestion, dispatch, retry, and lifecycle management of evaluation jobs. What happens inside an evaluation job (skills library application, ADR generation) is defined by separate feature specifications.
3. **Worker auto-scaling based on queue depth** — The feature requires that up to 20 workers can operate concurrently without degradation and that worker count is configurable. Automatic elastic scaling in response to queue depth is a future capability.
4. **Cross-region or multi-datacenter job queue replication** — Durability guarantees apply within the enterprise's primary infrastructure zone. Geo-redundant job replication is not in scope for v1.
5. **Job queue serving any system other than Agent Architect** — This is not a general-purpose enterprise job queue. It serves Agent Architect's evaluation pipeline exclusively.
6. **Prioritization logic beyond three defined levels** — The `HIGH`, `STANDARD`, and `DEFERRED` priority tiers are exhaustive for v1. Fine-grained per-project or per-team priority configuration is out of scope.
7. **Real-time developer-facing job status UI** — Job status is queryable by operators and auditors via the system interfaces defined in FR-QUEUE-022. A dedicated graphical dashboard for end-user job tracking is not in scope for this feature.
8. **Job payload encryption at rest** — The constitution prohibits permanent storage of raw source code content. Job payloads contain trigger metadata and references, not source code. Field-level encryption of job payloads beyond transport-layer security is not in scope for v1.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-QUEUE-001 | This feature's worker visibility timeout and SLA compliance targets depend directly on the maximum acceptable evaluation latency defined in PRD OQ-001 (still marked NEEDS CLARIFICATION). What is the end-to-end evaluation SLA from trigger receipt to ADR publication? | **[NEEDS CLARIFICATION]** Determines the visibility timeout configuration, retry backoff schedule, and the definition of "SLA degradation" used in all concurrency success criteria | Enterprise Architect + Engineering Manager |
| OQ-QUEUE-002 | Should jobs that are currently QUEUED (not yet dispatched) be cancellable by an authorized operator — for example, when a PR is closed or a spec is withdrawn before evaluation begins? Job cancellation affects the lifecycle state machine (FR-QUEUE-020) and requires a `CANCELLED` terminal state. | **[NEEDS CLARIFICATION]** A cancelled job that later produces an ADR creates a traceability gap; if cancellation is supported, ADR generation must be suppressed and the cancellation recorded in the violation register audit log | Enterprise Architect + DevOps Engineer |
| OQ-QUEUE-003 | The dead-letter queue retention is currently assumed to be indefinite (Assumption A-QUEUE-05), pending resolution of PRD OQ-002 on audit log retention periods. Should dead-letter jobs be subject to the same retention policy as completed job logs, or is indefinite retention until operator action the intended behavior? | **[NEEDS CLARIFICATION]** Indefinite dead-letter retention guarantees no permanent loss but creates unbounded storage growth; a retention policy aligned with the audit requirement avoids storage risk but requires automated dead-letter expiry logic | Technical Auditor + Legal/Compliance |

---

## Quality Checklist

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] All requirements are testable and unambiguous
- [x] Success criteria are measurable and technology-agnostic
- [x] All mandatory sections completed
- [x] Maximum 3 [NEEDS CLARIFICATION] markers

---

*Specification prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented and subject to revision upon stakeholder review. Open questions must be resolved before transitioning to technical design. Constitution constraints — including the 30-second webhook synchronous blocking prohibition and the stateless evaluation engine requirement — are reflected throughout this specification.*