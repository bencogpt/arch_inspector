# Feature Specification: End-to-End Evaluation Pipeline Integration

**Feature ID:** FEAT-PIPELINE-001
**Document Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`
**Parent PRD:** PRD-AGENT-ARCH-001
**Sprint Scope:** Phase 1 + Phase 2 Component Integration

---

## Overview

### Context and Problem Being Solved

Agent Architect's Phase 1 and Phase 2 work has produced individual components — trigger detection, standards evaluation, ADR generation, and Confluence publication — as isolated, separately developed units. Each component has been validated in isolation, but no tested path exists that connects a real-world trigger event all the way through to a published ADR in Confluence as a single, observable, end-to-end flow.

Without this integration, the system cannot be trusted in a production enterprise environment. A component that works in isolation may fail at its boundaries: a trigger classifier that correctly identifies a high-impact event may pass a payload the evaluation engine misinterprets; an ADR generator that produces valid markup may deliver it in a format the Confluence publisher rejects. These boundary failures are invisible until the pipeline is wired together and exercised as a whole.

Additionally, the project constitution mandates a 90-second trigger-to-publication SLA and requires the system to support concurrent evaluation of multiple simultaneous high-impact events without degradation. Neither of these guarantees can be made or measured until the full pipeline operates as an integrated unit.

### Why This Feature Matters Now

This integration is the gating milestone for production readiness. No further feature development is meaningful until the baseline pipeline delivers reliable, end-to-end behavior. Specifically:

1. **Audit obligations begin at activation.** The moment Agent Architect is connected to live GitLab repositories and SDD workflows, every high-impact decision it misses or mis-processes is an audit gap. Integration must be validated before the agent is connected to any production source.

2. **The 90-second SLA is a contract, not a goal.** The project constitution defines ADR generation latency under 90 seconds as a success condition. That SLA can only be measured, met, or failed against the integrated pipeline — not against individual components.

3. **Concurrent evaluation is an enterprise requirement.** Enterprise teams do not operate sequentially. Multiple developers submit PRs, create specs, and make decisions simultaneously. The pipeline must handle 20 concurrent evaluations under nominal load before any enterprise team can depend on it.

4. **Violation detection integrity depends on end-to-end fidelity.** A violation identified by the evaluation engine that is dropped, distorted, or omitted between the engine and the published ADR is a compliance failure. The integration must prove that violation data survives the full pipeline intact.

---

## Functional Requirements

### Pipeline Assembly and Wiring

**FR-001** — The system shall provide a single, unified pipeline that accepts a trigger event at entry and produces a published ADR in Confluence at exit, traversing all intermediate components (trigger classification, standards evaluation, ADR generation, and Confluence publication) without manual intervention at any stage.

**FR-002** — The pipeline shall pass a structured, validated event payload between each component stage. The payload arriving at each stage must contain all outputs produced by all prior stages, such that any stage can reference the full processing history of the event.

**FR-003** — The pipeline shall enforce strict stage sequencing: trigger classification must complete before evaluation begins; evaluation must complete before ADR generation begins; ADR generation must complete before publication is attempted. No stage shall operate on an incomplete upstream payload.

**FR-004** — When any pipeline stage produces an error or incomplete output, the pipeline shall halt processing for that event at the failed stage, record the failure with full context, and not proceed to subsequent stages with a degraded payload.

**FR-005** — The pipeline shall support re-entry at any stage for a previously halted event, allowing operators to resume processing after a failure is resolved without restarting the full pipeline from the trigger event.

### End-to-End Behavioral Fidelity

**FR-006** — The pipeline shall preserve all content produced by the evaluation engine — including every identified violation, its severity, its domain, and its source citation — in the final published ADR. No evaluation output shall be silently dropped, truncated, or modified between the evaluation stage and the Confluence publication stage.

**FR-007** — The pipeline shall preserve the unique ADR identifier assigned during generation through to the published Confluence page. The identifier visible in Confluence shall be identical to the identifier recorded in the agent's internal ADR register.

**FR-008** — The pipeline shall apply the correct ADR status — `Accepted`, `Accepted with Violations`, or `Blocked` — consistently across all output targets: the internal ADR register, the Confluence page, and any downstream notifications. No output target shall display a status that differs from the others for the same evaluation event.

**FR-009** — When a trigger event is classified as routine and does not require evaluation, the pipeline shall record this classification in the activity log and exit cleanly without invoking any downstream stages. No partial artifacts shall be created for routine events.

### SLA Enforcement

**FR-010** — The pipeline shall complete the full sequence from trigger event receipt to confirmed Confluence publication within 90 seconds for any single evaluation under nominal operating conditions.

**FR-011** — The pipeline shall define "nominal operating conditions" as: evaluation load at or below 20 concurrent high-impact events, all external systems (Confluence, GitLab) responding within their documented SLA windows, and the skills library fully loaded into the evaluation engine.

**FR-012** — The pipeline shall record a timestamp at each stage boundary — trigger receipt, classification complete, evaluation complete, ADR generation complete, and publication confirmed — enabling elapsed time to be measured between any two stages for any individual event.

**FR-013** — When an individual event's pipeline duration exceeds 90 seconds, the system shall emit a latency breach event visible in the agent's activity log and flag the event for operator review. Latency breaches shall not cause the evaluation to be abandoned unless a timeout threshold is separately breached.

### Concurrent Evaluation

**FR-014** — The pipeline shall process a minimum of 20 concurrent high-impact evaluation events without any individual event's pipeline duration exceeding 90 seconds due solely to resource contention with concurrent events.

**FR-015** — Concurrent evaluations shall be fully isolated from one another. A failure, delay, or abnormal output in one evaluation shall not affect the processing, timing, or output of any other concurrent evaluation.

**FR-016** — The pipeline shall maintain a complete, accurate activity log entry for every concurrent event, with no log entries from concurrent evaluations overwriting, merging with, or omitting entries from other concurrent evaluations.

### Validation and Testing Harness

**FR-017** — The integrated pipeline shall be exercisable against a defined set of reference scenarios — covering compliant decisions, major violations, critical violations, and routine events — that produce verified, expected outputs. These scenarios shall serve as the acceptance test suite for the pipeline integration.

**FR-018** — The acceptance test suite shall include at minimum: one scenario per trigger source type (SDD spec, GitLab PR, Claude Code decision), one scenario for each ADR status outcome (`Accepted`, `Accepted with Violations`, `Blocked`), and one scenario exercising 20 concurrent evaluations.

**FR-019** — The pipeline shall produce identical outputs when the same reference scenario is executed multiple times. Non-deterministic evaluation outcomes for identical inputs constitute a pipeline integrity failure.

**FR-020** — The validation harness shall be operable against a non-production environment that mirrors the production pipeline configuration, without connecting to live GitLab repositories, live SDD workspaces, or the production Confluence space.

### Observability of the Integrated Pipeline

**FR-021** — The pipeline shall emit a single, correlated trace identifier for each trigger event that appears in every log entry produced across all stages for that event. Operators shall be able to retrieve the complete processing record for any event using only its trace identifier.

**FR-022** — The pipeline shall expose a real-time status view of in-progress evaluations, showing for each: the trace identifier, the current stage, elapsed time, and the source trigger type. This view shall update without requiring a page reload or manual query.

**FR-023** — The pipeline shall produce a structured summary record for each completed evaluation — including total duration, stage durations, compliance outcome, and publication status — that is queryable by operators and feeds the architectural health dashboard defined in FR-030 of the PRD.

---

## User Stories

### Pipeline Reliability

**US-PIPE-001** *(P1)*
As **Alex (Enterprise Architect)**, I want every high-impact spec, PR, and Claude Code decision to flow automatically from detection to a published ADR without gaps or manual handoffs so that I can trust the audit trail is complete without monitoring each step myself.

**US-PIPE-002** *(P1)*
As **Taylor (Technical Auditor)**, I want every ADR in Confluence to contain exactly the evaluation findings the agent produced — no missing violations, no altered severity levels — so that the audit record accurately reflects the architectural state at the time of the decision.

**US-PIPE-003** *(P1)*
As **Jordan (Senior Developer)**, I want pipeline failures that halt my evaluation to be visible and actionable so that I know my decision is pending review rather than silently unprocessed.

**US-PIPE-004** *(P2)*
As **Sam (Engineering Manager)**, I want the pipeline to process multiple simultaneous evaluations from my team's concurrent PRs and specs without any evaluation being delayed or lost so that team velocity is not constrained by evaluation throughput.

### SLA and Performance

**US-PIPE-005** *(P1)*
As **Jordan (Senior Developer)**, I want the evaluation and ADR publication for my submitted spec or PR to complete within 90 seconds so that feedback is available before I have context-switched to other work.

**US-PIPE-006** *(P2)*
As **Sam (Engineering Manager)**, I want to be notified when a specific evaluation exceeds the 90-second SLA so that I can investigate infrastructure or configuration issues before they affect team workflow.

### Testing and Validation

**US-PIPE-007** *(P1)*
As **Alex (Enterprise Architect)**, I want the integrated pipeline to be validated against a defined set of reference scenarios before it is connected to any live system so that I have confidence the system will behave correctly from the first day of production use.

**US-PIPE-008** *(P2)*
As **Morgan (DevOps Engineer)**, I want to run the full pipeline acceptance test suite against a non-production environment that mirrors production configuration so that I can verify pipeline integrity after any configuration change without risk to live data.

**US-PIPE-009** *(P2)*
As **Morgan (DevOps Engineer)**, I want the pipeline to be executable stage-by-stage with observable intermediate outputs so that I can isolate the source of any failure during operations without full pipeline re-execution.

### Observability

**US-PIPE-010** *(P2)*
As **Sam (Engineering Manager)**, I want to see a real-time view of in-progress evaluations so that during high-activity periods I can confirm the pipeline is keeping pace with team output.

**US-PIPE-011** *(P2)*
As **Morgan (DevOps Engineer)**, I want every log entry for an evaluation event to share a single trace identifier so that I can reconstruct the complete processing history of any event from a single query, even when concurrent evaluations produce interleaved log output.

**US-PIPE-012** *(P3)*
As **Alex (Enterprise Architect)**, I want the pipeline's stage-level timing data to feed the architectural health dashboard so that I can identify whether SLA breaches correlate with specific trigger types, violation patterns, or load conditions.

### Failure Handling and Recovery

**US-PIPE-013** *(P1)*
As **Morgan (DevOps Engineer)**, I want a pipeline failure at any stage to halt that event's processing cleanly — without corrupting the state of other concurrent evaluations — so that one bad event does not compromise the integrity of the entire queue.

**US-PIPE-014** *(P2)*
As **Morgan (DevOps Engineer)**, I want to resume a halted evaluation from the failed stage after resolving the failure, without re-executing the stages that already completed successfully, so that recovery is efficient and does not produce duplicate intermediate artifacts.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Complete Compliant Flow — Spec Trigger to Published ADR

**Story Reference:** US-PIPE-001, US-PIPE-002, US-PIPE-005

> **Given** a developer submits a new SDD spec that contains a high-impact DBMS selection compliant with the enterprise catalog
> **When** the pipeline receives the trigger event
> **Then** the pipeline completes classification, evaluation, ADR generation, and Confluence publication in sequence; the published ADR carries status `Accepted`; all evaluation findings are present in the published ADR; and the total elapsed time from trigger receipt to publication confirmation does not exceed 90 seconds.

**Verification:**
- Confluence ADR page exists within 90 seconds of trigger event timestamp
- ADR status in Confluence is `Accepted`
- ADR contains compliance confirmation statement naming the evaluated practices and skills library version
- No violation section is present in the published ADR
- Pipeline activity log shows a timestamp at every stage boundary with no gaps
- Internal ADR register entry matches Confluence page content exactly

---

### Scenario 2: Complete Violation Flow — PR Trigger with Major Violation

**Story Reference:** US-PIPE-001, US-PIPE-002, US-PIPE-007

> **Given** a GitLab PR is submitted that introduces a synchronous service coupling pattern classified as a Major violation of the enterprise Architecture Style domain
> **When** the pipeline classifies the PR as high-impact and completes evaluation
> **Then** the pipeline generates an ADR with status `Accepted with Violations`; the published Confluence ADR contains a Violation Notice section with the practice name, domain, severity (`Major`), and deviation description exactly as produced by the evaluation engine; the violation register entry is created with status `Open`; and the total pipeline duration does not exceed 90 seconds.

**Verification:**
- Violation Notice section in Confluence contains all four required fields, none truncated or altered from evaluation engine output
- ADR status is `Accepted with Violations` consistently in Confluence, the internal register, and any notifications sent
- Violation register entry exists with status `Open` and a back-reference to the ADR identifier
- Pipeline trace shows evaluation stage produced violation data and ADR generation stage consumed it without modification

---

### Scenario 3: Critical Violation — Pipeline Halts at Publication Stage

**Story Reference:** US-PIPE-001, US-PIPE-003, US-PIPE-013

> **Given** a spec defines a data model that stores PII in a non-approved, non-encrypted DBMS configuration classified as a Critical violation
> **When** the pipeline completes evaluation and ADR generation
> **Then** the pipeline halts at the publication stage without creating a Confluence page; the ADR status in the internal register is set to `Blocked`; Alex and Sam receive block notifications; and the pipeline activity log records the halt point, the violation details, and the notification delivery status.

**Verification:**
- No Confluence page exists for this ADR at any point before an authorized override is submitted
- Internal ADR register status is `Blocked`
- Notification delivery to Alex and Sam is logged with timestamp and delivery confirmation
- Pipeline activity log shows clean halt at the publication stage with no downstream activity
- All other concurrent evaluations in the pipeline at the same time are unaffected

---

### Scenario 4: 20 Concurrent Evaluations Within SLA

**Story Reference:** US-PIPE-004, US-PIPE-005

> **Given** 20 high-impact trigger events are submitted to the pipeline simultaneously — a mix of SDD specs, GitLab PRs, and Claude Code decisions with varying compliance outcomes
> **When** the pipeline processes all 20 events concurrently
> **Then** every event completes its full pipeline sequence within 90 seconds; each event's output (published ADR or blocked ADR) is correct and complete; no event's log entries are merged with or overwrite another event's log entries; and no evaluation result is applied to the wrong ADR.

**Verification:**
- All 20 pipeline trace identifiers are distinct and each trace contains only entries for its own event
- All 20 events complete within 90 seconds of their individual trigger receipt timestamps
- Each published ADR in Confluence contains content sourced exclusively from its own triggering artifact
- Violation register entries, where applicable, reference the correct ADR identifiers
- No evaluation outcome from one concurrent event appears in another event's ADR

---

### Scenario 5: Stage Failure — Clean Halt and Recovery

**Story Reference:** US-PIPE-003, US-PIPE-013, US-PIPE-014

> **Given** a high-impact trigger is in-flight and the Confluence publication stage encounters an availability failure after the ADR has been successfully generated
> **When** the publication stage fails
> **Then** the pipeline halts cleanly at the publication stage; trigger classification, evaluation, and ADR generation results are preserved in the internal state; no partial or malformed Confluence page is created; the event is flagged in the activity log as `Publication Halted — Pending Retry`; and the failure does not affect any other concurrent evaluations.

**Verification:**
- No partial Confluence page exists for the failed event
- Trigger classification, evaluation assessment, and generated ADR content are retrievable from internal state
- Activity log entry for the event shows stage-boundary timestamps for the completed stages and a failure record for the publication stage
- All other events being concurrently processed at the time of the failure are unaffected

> **Given** the Confluence availability issue is resolved and an operator initiates pipeline recovery for the halted event
> **When** the pipeline resumes from the publication stage
> **Then** the ADR is published to Confluence using the originally generated content — not regenerated — and the Confluence page timestamp reflects the actual publication time.

**Verification:**
- Published ADR content is byte-for-byte identical to the internally stored generated ADR
- Confluence page creation timestamp is the recovery publication time, not the original generation time
- Pipeline trace shows the resumed stage and completion, linked to the original trace identifier
- No duplicate Confluence page is created for this event

---

### Scenario 6: Routine Event — Pipeline Exits Without Evaluation

**Story Reference:** US-PIPE-001 (negative path)

> **Given** a GitLab PR is submitted that modifies only unit test files and documentation comments
> **When** the pipeline receives the trigger event and the classifier evaluates it
> **Then** the pipeline records the classification as `Routine — No Action` and exits after the classification stage without invoking evaluation, ADR generation, or publication.

**Verification:**
- No ADR exists in internal register or Confluence for this event
- Activity log contains exactly one entry for this event: the classification outcome `Routine — No Action`
- No notifications are sent to any stakeholder for this event
- Pipeline processing time for routine classification is logged and does not contribute to SLA measurement

---

### Scenario 7: Identical Input Produces Identical Output

**Story Reference:** US-PIPE-007 (determinism requirement)

> **Given** a reference scenario is executed twice against the same pipeline configuration with the same input trigger payload
> **When** both executions complete
> **Then** both produce structurally and semantically identical ADRs — same status, same violation findings, same compliance confirmation, same evaluated practices — and both complete within 90 seconds.

**Verification:**
- Both ADRs share identical status, violation counts, violation severities, and evaluated practice lists
- Both pipeline executions complete within 90 seconds
- Idempotency detection prevents the second execution from creating a duplicate Confluence page if both reach publication

---

## Success Criteria

### End-to-End Completeness

| Criterion | Target |
|---|---|
| Percentage of high-impact trigger events that produce a fully published or correctly blocked ADR without operator intervention | ≥ 98% across the acceptance test suite |
| Percentage of evaluation findings (violations, compliance confirmations) produced by the evaluation engine that appear unaltered in the published ADR | 100% — zero acceptable loss |
| Percentage of ADRs where the status in Confluence, the internal register, and notifications are consistent with one another | 100% |

### SLA Performance

| Criterion | Target |
|---|---|
| Percentage of single-event evaluations completing trigger-to-publication within 90 seconds under nominal conditions | ≥ 95% across the acceptance test suite |
| Percentage of evaluations completing within 90 seconds when 20 concurrent events are processed simultaneously | ≥ 95% |
| Maximum observed pipeline duration for any single event in the 20-concurrent-evaluation load scenario | ≤ 120 seconds (hard ceiling; any result above this is a blocking failure) |

### Reliability and Resilience

| Criterion | Target |
|---|---|
| Percentage of pipeline stage failures that halt cleanly without affecting any other concurrent evaluation | 100% |
| Percentage of halted evaluations that recover successfully to a correct, published ADR upon operator-initiated retry | ≥ 95% |
| Percentage of routine events correctly classified and exited without generating any downstream artifact | 100% — false positives here consume capacity and create spurious records |

### Observability and Traceability

| Criterion | Target |
|---|---|
| Percentage of evaluation events for which the complete processing record is retrievable using only the trace identifier | 100% |
| Percentage of concurrent evaluation log entries correctly attributed to their own trace (no interleaving pollution) | 100% |
| Time for an operator to retrieve the full pipeline trace for a specific event given its trace identifier | ≤ 30 seconds |

### Validation Integrity

| Criterion | Target |
|---|---|
| Percentage of reference scenarios in the acceptance test suite that produce the expected output on first execution | ≥ 95% before pipeline is connected to any live system |
| Percentage of reference scenarios that produce identical outputs on repeated execution (determinism) | 100% |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-PIPE-01 | All Phase 1 and Phase 2 components (trigger classifier, evaluation engine, ADR generator, Confluence publisher) have defined, stable interfaces — including their input payload schemas and output contracts — at the time this integration begins | Unstable interfaces require interface stabilization work before wiring; timeline extends |
| A-PIPE-02 | A non-production environment that mirrors the production pipeline configuration is available and accessible for validation testing, including a non-production Confluence space with the same API access level as production | Without a mirrored environment, validation testing must occur against production, introducing risk |
| A-PIPE-03 | The 90-second SLA applies to the pipeline under the specific definition of "nominal operating conditions" stated in FR-011 (≤20 concurrent events, external systems within their own SLA windows); the SLA does not apply when external systems are degraded | If the SLA is interpreted as absolute regardless of external dependencies, it becomes unmeasurable and unachievable |
| A-PIPE-04 | The 20-concurrent-evaluation load figure is a documented enterprise requirement, not an estimate; production workloads are not expected to routinely exceed this figure during the initial rollout period | If production regularly exceeds 20 concurrent evaluations, the validated load profile does not cover actual usage and performance degrades in untested territory |
| A-PIPE-05 | The acceptance test suite reference scenarios exist or will be defined as part of this feature; the pipeline integration spec does not assume pre-existing scenarios are available from prior phases | If reference scenarios are not created as part of this feature, validation criteria (FR-017, FR-018) cannot be met |
| A-PIPE-06 | "Stage failure" and "pipeline halt" behavior — meaning what each component does when it receives a malformed payload or encounters an error — is a specified contract for each individual component from Phase 1/2; this feature wires those behaviors together, not defines them | If individual components do not have defined error contracts, clean halt behavior must be designed here, expanding scope |
| A-PIPE-07 | The skills library version used during evaluation is recorded as part of the evaluation stage's output payload and is therefore available to the ADR generator to include in the published ADR without requiring a separate lookup | If version tracking was not built into the evaluation stage, this is a gap that must be addressed before pipeline wiring |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **New component development** — This feature wires existing Phase 1 and Phase 2 components. It does not build new trigger classifiers, evaluation logic, ADR template structures, or Confluence integration capabilities. Those belong to the phases that produced those components.
2. **Evaluation logic changes** — If the reference scenarios reveal gaps in what the evaluation engine assesses, those gaps are raised as findings for the evaluation engine's feature owner. This pipeline integration does not modify evaluation behavior.
3. **Performance optimization of individual components** — If a component is identified as the bottleneck causing SLA breaches, that optimization is the component owner's scope. This feature defines the measurement and detection of SLA breaches, not their resolution within individual components.
4. **Production cutover and live system connection** — This feature validates the pipeline in a non-production environment. The decision to connect the validated pipeline to live GitLab repositories, SDD workspaces, and the production Confluence space is a separate operational milestone.
5. **Historical backfill pipeline** — Processing existing pre-activation specs, PRs, and decisions through the pipeline is out of scope per PRD assumption A-10.
6. **Per-project pipeline configuration variants** — The pipeline validated in this feature operates against a single enterprise configuration. Per-project overrides or variant pipeline configurations are a future capability.
7. **Load testing beyond 20 concurrent evaluations** — Scalability beyond the stated nominal load is a future concern. This feature validates at exactly the documented enterprise requirement; capacity planning beyond that threshold is out of scope.
8. **Notification channel integration** — This feature confirms that notification events are emitted and logged by the pipeline; it does not validate delivery to specific communication platforms (Slack, Teams, email), which is the responsibility of the notification integration component.
9. **UI or dashboard construction** — This feature requires the pipeline to produce the data that feeds dashboards and real-time views (FR-022, FR-023); it does not build the dashboard interface itself.
10. **Violation register query interface** — This feature confirms the violation register is written correctly by the integrated pipeline; the queryable interface for operators is a separate feature.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-PIPE-001 | What constitutes "confirmed publication" from the pipeline's perspective — the moment the Confluence API call returns success, or the moment the page is verified readable by a subsequent read call? The answer determines where the 90-second SLA clock stops and whether the pipeline requires a post-write verification step. **[NEEDS CLARIFICATION]** | Affects SLA measurement definition, adds or removes a verification step in the publication stage, and has direct implications for latency budget allocation across stages | Enterprise Architect + DevOps Engineer |
| OQ-PIPE-002 | Is the operator who can initiate pipeline recovery on a halted event (FR-005, US-PIPE-014) restricted to architects and engineering managers, or can any authorized system operator perform this action? The answer determines the access control requirements for the recovery capability. **[NEEDS CLARIFICATION]** | Determines access control scope for the recovery workflow; if restricted to architects, recovery times may be longer during off-hours, affecting the practical resilience of the pipeline | Enterprise Architect + Engineering Manager |
| OQ-PIPE-003 | When 20 concurrent evaluations are submitted for load validation testing, should they represent a worst-case scenario (all 20 are high-impact with violations requiring full evaluation depth) or a realistic distribution (e.g., a mix of compliant, violated, and blocked outcomes)? The answer determines whether the SLA target is validated against worst-case load or representative load. **[NEEDS CLARIFICATION]** | A worst-case load test is a stricter and more conservative validation; a representative load test may pass while worst-case fails; the choice determines confidence level in the SLA guarantee | Enterprise Architect + Engineering Manager |

---

*Document prepared following Spec Kit `speckit.specify` methodology. All component interfaces from Phase 1 and Phase 2 are assumed stable at the time this integration begins. All assumptions are subject to revision upon component interface review. Open questions must be resolved before integration wiring begins.*