# Feature Specification: Trigger Classifier

**Feature ID:** FEAT-TC-001
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect activates on high-impact architectural decisions — but only on those decisions. The development workflow generates continuous noise: routine PRs, minor spec updates, incremental code changes, and exploratory Claude Code sessions that carry no architectural significance. Without a precise, deterministic gate separating signal from noise, the agent either floods teams with irrelevant ADRs and false violations, or it silently misses the decisions that matter most.

The Trigger Classifier is that gate. It is the first component every inbound event encounters. It applies a closed, versioned ruleset to every queued event and makes a single, unambiguous classification decision: **HIGH_IMPACT**, **ROUTINE**, or **AMBIGUOUS**. Only HIGH_IMPACT events proceed to evaluation. ROUTINE events are logged and discarded. AMBIGUOUS events are escalated to a human for classification before any evaluation occurs.

### Why This Feature Matters Now

Three conditions make a deterministic classifier essential at this stage:

1. **Volume control.** Without accurate classification, the agent's evaluation engine is invoked on every commit, every spec file save, and every Claude session — creating latency, noise, and alert fatigue that destroys developer trust in the tool.

2. **Audit integrity.** The PRD establishes that ADRs must be generated for every high-impact decision and only those decisions. A classifier that incorrectly elevates routine events creates spurious ADRs; one that misses genuine decisions creates gaps in the audit trail. Both outcomes are compliance failures.

3. **Governance anchor.** The impact classification rules (HIR-001 through HIR-005, CC-001 through CC-003) represent the enterprise's explicit definition of what constitutes an architectural decision worth recording. Encoding these rules in a versioned, testable classifier makes that definition transparent, auditable, and consistently applied — not left to individual judgment.

---

## Functional Requirements

### Event Ingestion & Queue Management

**FR-TC-001** — The classifier shall receive all inbound trigger events from a shared event queue, processing them in the order they are received without prioritization between event types.

**FR-TC-002** — The classifier shall accept trigger events from exactly three sources: SDD Spec-kit/BMAD spec creation events, GitLab pull request events, and Claude Code session decision signals. Events from any other source shall be rejected and logged as `UNKNOWN_SOURCE`.

**FR-TC-003** — Each event received by the classifier shall be assigned a unique classifier event identifier upon receipt, before any classification logic is applied.

**FR-TC-004** — The classifier shall produce a classification output within a bounded time window from event receipt, after which an unclassified event shall be treated as AMBIGUOUS and escalated. [NEEDS CLARIFICATION — OQ-TC-001: What is the maximum acceptable classification latency before an event defaults to AMBIGUOUS?]

**FR-TC-005** — The classifier shall process events from all three trigger sources concurrently; events from one source type shall not block classification of events from another source type.

### Classification Ruleset Application

**FR-TC-006** — The classifier shall apply the closed High-Impact Ruleset (HIR-001 through HIR-005) to every GitLab pull request event and every SDD spec event. The ruleset shall be the exclusive basis for classification; no rules outside this defined set shall influence the classification outcome.

**FR-TC-007** — The classifier shall apply the Claude Code signal list (CC-001 through CC-003) to every Claude Code session event. The signal list shall be the exclusive basis for classification of Claude Code events.

**FR-TC-008** — An event shall be classified as **HIGH_IMPACT** if and only if at least one rule from the applicable ruleset evaluates as true against the event's attributes.

**FR-TC-009** — An event shall be classified as **ROUTINE** if and only if every rule from the applicable ruleset evaluates as false against the event's attributes and no ambiguity condition is present.

**FR-TC-010** — An event shall be classified as **AMBIGUOUS** if the event's attributes are insufficient to evaluate one or more applicable rules to a definitive true or false outcome.

**FR-TC-011** — Classification rules (HIR-001 through HIR-005, CC-001 through CC-003) shall be maintained in the versioned skills library as external configuration. Changes to rule content or thresholds shall not require changes to classifier behavior logic.

**FR-TC-012** — The classifier shall record which specific rule(s) triggered a HIGH_IMPACT classification in the event's classification record. When multiple rules match, all matching rules shall be recorded.

**FR-TC-013** — Rule evaluation shall be deterministic: identical event inputs evaluated against the same rule version shall always produce identical classification outputs.

### HIGH_IMPACT Event Handling

**FR-TC-014** — Events classified as HIGH_IMPACT shall be forwarded to the evaluation engine queue with their classifier event identifier, source metadata, original event payload, and the list of triggered rule identifiers.

**FR-TC-015** — HIGH_IMPACT classification shall be recorded in the activity log with: classifier event identifier, source type, classification outcome, triggered rule identifiers, rule library version used, and timestamp.

### ROUTINE Event Handling

**FR-TC-016** — Events classified as ROUTINE shall be logged with: classifier event identifier, source type, classification outcome, and timestamp. No evaluation shall be initiated and no ADR shall be generated.

**FR-TC-017** — No notification shall be sent to any stakeholder for ROUTINE-classified events.

**FR-TC-018** — ROUTINE event records shall be queryable by authorized users for a period consistent with the enterprise audit log retention requirement.

### AMBIGUOUS Event Handling

**FR-TC-019** — Events classified as AMBIGUOUS shall trigger the emission of a `TRIGGER_AMBIGUOUS` event that delivers a human-readable escalation notice to the responsible authorized architect via the team's configured notification channel.

**FR-TC-020** — The escalation notice for an AMBIGUOUS event shall identify: the classifier event identifier, the event source type, the attribute(s) that could not be conclusively evaluated, and the rule(s) that could not be definitively resolved.

**FR-TC-021** — An AMBIGUOUS event shall remain in a pending state until an authorized architect provides an explicit manual classification (HIGH_IMPACT or ROUTINE). The classifier shall not make an assumption on behalf of the human reviewer.

**FR-TC-022** — When an authorized architect provides a manual classification for an AMBIGUOUS event, the classifier shall process the event according to the manually-assigned classification, record the human classifier's identity and timestamp in the classification record, and proceed as though the classification had been automatic.

**FR-TC-023** — An AMBIGUOUS event for which no human classification is received within a configurable escalation window shall be re-escalated to the authorized architect and engineering manager. The event shall remain pending until resolved.

**FR-TC-024** — If an AMBIGUOUS event that is subsequently manually classified as HIGH_IMPACT results in an ADR, the ADR shall record that the classification required human resolution, including the classifier identity and the ambiguous attribute(s).

### Ruleset Versioning & Configuration

**FR-TC-025** — The classifier shall record the version identifier of the rule library used for every classification. This version identifier shall be included in all classification records and all ADRs generated from events classified by this classifier.

**FR-TC-026** — When the rule library is updated to a new version, in-progress AMBIGUOUS events awaiting human resolution shall be evaluated against the rule version that was current at the time of their receipt, not the new version.

**FR-TC-027** — Classification threshold values (e.g., numeric thresholds within HIR rules such as minimum number of affected components) shall be configurable by authorized architects without requiring a system deployment. Changes take effect on events received after the configuration change is applied.

**FR-TC-028** — The classifier shall expose its current active rule library version and all configurable thresholds to authorized architects via a read-accessible configuration view.

### Activity Logging

**FR-TC-029** — Every classification decision shall produce an immutable log entry containing: classifier event identifier, source type, event receipt timestamp, classification timestamp, classification outcome, rule version, triggered rule identifiers (for HIGH_IMPACT), ambiguous attribute identifiers (for AMBIGUOUS), and — where applicable — human classifier identity.

**FR-TC-030** — Classification log entries shall be structured and queryable, supporting filter by: time range, source type, classification outcome, rule identifier, and project identifier.

---

## User Stories

### Primary Flow: Automatic Classification

**US-TC-001** *(P1)*
As **Alex (Enterprise Architect)**, I want every inbound trigger event to be automatically classified against the enterprise ruleset so that only decisions that meet our definition of architectural significance are evaluated, and my team is not notified about routine development activity.

**US-TC-002** *(P1)*
As **Jordan (Senior Developer)**, I want my pull request to be classified without any action required from me so that architectural review happens transparently within my existing workflow and does not add manual steps to my process.

**US-TC-003** *(P1)*
As **Taylor (Technical Auditor)**, I want every classification decision to be logged with the rule version that was applied so that I can demonstrate to auditors that architectural significance determinations were made against a defined, consistent standard and not ad hoc.

### Ambiguous Event Escalation

**US-TC-004** *(P1)*
As **Alex (Enterprise Architect)**, I want to be notified immediately when an event cannot be deterministically classified so that I can provide the classification before the event is either incorrectly evaluated or silently dropped.

**US-TC-005** *(P2)*
As **Alex (Enterprise Architect)**, I want the escalation notice for an ambiguous event to explain exactly which attribute could not be evaluated so that I can make an informed classification decision quickly without needing to investigate the source artifact myself.

**US-TC-006** *(P2)*
As **Sam (Engineering Manager)**, I want to be included in re-escalations for unresolved ambiguous events that exceed the response window so that pending architectural decisions do not stall silently while waiting for a single reviewer.

### Ruleset Management

**US-TC-007** *(P2)*
As **Alex (Enterprise Architect)**, I want to adjust classification thresholds without requiring a system deployment so that the enterprise's definition of "high impact" can evolve with our architecture without creating a delivery dependency on the engineering team.

**US-TC-008** *(P2)*
As **Alex (Enterprise Architect)**, I want to know which version of the ruleset was applied to any given classification so that when rules are updated, I can identify which past events were classified under older criteria if a review is needed.

**US-TC-009** *(P3)*
As **Sam (Engineering Manager)**, I want to query the classification activity log filtered by outcome, project, and time range so that I can understand the volume and distribution of high-impact decisions my teams are making over time.

### Routine Event Handling

**US-TC-010** *(P1)*
As **Morgan (DevOps Engineer)**, I want routine PRs (unit test updates, documentation comments, dependency patches) to be classified as ROUTINE and silently logged so that pipeline performance is not degraded and developers are not interrupted by irrelevant notifications.

---

## User Scenarios & Acceptance Criteria

### Scenario TC-1: Straightforward HIGH_IMPACT Classification (GitLab PR)

**Story Reference:** US-TC-001, US-TC-002

> **Given** a GitLab pull request is submitted that introduces a new service boundary definition, changing the interaction contracts between three existing services
> **When** the classifier receives the PR event from the queue
> **Then** the classifier evaluates the event against HIR-001 through HIR-005, identifies that at least one HIR rule is satisfied, classifies the event as HIGH_IMPACT, records the triggered rule identifier(s) in the classification record, and forwards the event to the evaluation engine queue.

**Verification:**
- Event classification record shows outcome `HIGH_IMPACT`
- At least one triggered rule identifier is present in the classification record
- Event payload and triggered rule list are present in the evaluation engine queue
- Activity log entry is created with all required fields including rule library version
- Classification completes within the configured latency bound

---

### Scenario TC-2: ROUTINE Classification (Test-Only PR)

**Story Reference:** US-TC-010, US-TC-002

> **Given** a GitLab pull request is submitted that modifies only unit test files and inline documentation comments, touching no service boundaries, data models, API contracts, or configuration
> **When** the classifier receives the PR event from the queue
> **Then** the classifier evaluates the event, finds no HIR rule satisfied and no ambiguity, classifies the event as ROUTINE, and logs the event without forwarding it to evaluation.

**Verification:**
- Event classification record shows outcome `ROUTINE`
- No entry appears in the evaluation engine queue for this event
- No ADR is generated
- No stakeholder notification is sent
- Activity log entry is created with outcome `ROUTINE` and timestamp
- PR author receives no communication from the agent

---

### Scenario TC-3: AMBIGUOUS Event — Human Resolution Required

**Story Reference:** US-TC-004, US-TC-005

> **Given** an SDD spec event is received whose attributes are partially structured — it contains a `decision-type` field but with an unrecognized value that does not map to any HIR rule's evaluation criteria
> **When** the classifier processes the event
> **Then** the classifier classifies the event as AMBIGUOUS, emits a `TRIGGER_AMBIGUOUS` event, sends an escalation notice to the authorized architect identifying the unresolvable attribute and the rule(s) that could not be evaluated, and places the event in a pending state.

**Verification:**
- Event classification record shows outcome `AMBIGUOUS`
- Escalation notice is delivered to the authorized architect's configured notification channel
- Escalation notice identifies the specific attribute that could not be evaluated and the affected rule identifiers
- Event is not forwarded to the evaluation engine
- No ADR is generated or partially generated
- Activity log entry is created with outcome `AMBIGUOUS`

> **Given** the architect receives the escalation notice and reviews the pending event
> **When** the architect provides a manual classification of HIGH_IMPACT with their identity
> **Then** the event is processed as HIGH_IMPACT, the classification record is updated to include the human classifier's identity and the timestamp of manual classification, and the event is forwarded to the evaluation engine.

**Verification:**
- Classification record updated with human classifier identity, classification timestamp, and original ambiguous attribute(s)
- Event forwarded to evaluation engine queue
- If an ADR is subsequently generated, it contains a note that classification required human resolution

---

### Scenario TC-4: AMBIGUOUS Event — Escalation Window Exceeded

**Story Reference:** US-TC-006, US-TC-004

> **Given** an AMBIGUOUS event has been pending human classification for longer than the configured escalation window with no response
> **When** the escalation window expires
> **Then** the classifier re-escalates the event, sending a renewed notification to both the authorized architect and the engineering manager, and continues holding the event in pending state without assuming a classification.

**Verification:**
- Re-escalation notification is sent at the configured window boundary (not before, not significantly after)
- Engineering manager is included in the re-escalation notification
- Event remains in pending state — it is not automatically classified
- Re-escalation is recorded in the activity log

---

### Scenario TC-5: Claude Code HIGH_IMPACT Classification

**Story Reference:** US-TC-001, US-TC-003

> **Given** a Claude Code session produces a decision signal matching CC-001 (DBMS selection event) for an active project
> **When** the classifier receives the session event from the queue
> **Then** the classifier evaluates the event against CC-001 through CC-003, identifies a match, classifies the event as HIGH_IMPACT with the triggered CC rule recorded, and forwards the event to the evaluation engine.

**Verification:**
- Event classified as HIGH_IMPACT
- CC rule identifier (e.g., CC-001) is recorded in the classification record
- Event forwarded to evaluation engine with source type identified as `CLAUDE_CODE`
- Activity log entry created with all required fields

---

### Scenario TC-6: Rule Library Version Change During Active Pending Events

**Story Reference:** US-TC-008, FR-TC-026

> **Given** two AMBIGUOUS events are pending human classification and a new version of the rule library is deployed
> **When** the rule library version changes
> **Then** the pending events continue to be associated with the rule library version that was current at the time of their receipt, and new events received after the version change are evaluated against the new rule version.

**Verification:**
- Pending event classification records retain the original rule library version
- New events received post-update show the new rule library version in their records
- No automatic re-evaluation of pending events occurs on rule library update
- Activity log shows the rule version transition point

---

### Scenario TC-7: Duplicate Event Detection

> **Given** the same GitLab PR event is delivered to the classifier twice (e.g., due to webhook retry from GitLab)
> **When** the classifier receives the second delivery of the same event
> **Then** the classifier detects the duplicate by matching the source event identifier, logs the duplicate receipt, and discards it without producing a second classification or forwarding to the evaluation engine.

**Verification:**
- Only one classification record exists for the PR event
- Second event receipt is logged as `DUPLICATE_DISCARDED`
- No second entry appears in the evaluation engine queue
- No duplicate ADR is generated

---

## Success Criteria

### Classification Accuracy

| Criterion | Target |
|---|---|
| Correct classification rate for HIGH_IMPACT events (measured against a validated test event set covering all HIR and CC rules) | ≥ 97% |
| False positive rate (ROUTINE events incorrectly elevated to HIGH_IMPACT) | ≤ 3% |
| False negative rate (HIGH_IMPACT events incorrectly classified as ROUTINE) | ≤ 2% |
| AMBIGUOUS escalation accuracy (events that genuinely cannot be deterministically classified reach human review rather than being guessed) | 100% |

### Processing Performance

| Criterion | Target |
|---|---|
| Percentage of events classified within the bounded latency window | ≥ 99% |
| AMBIGUOUS escalation notice delivered to the authorized architect within the configured alert window | ≥ 99% |
| Duplicate events silently discarded without producing evaluation traffic | 100% |

### Audit & Traceability

| Criterion | Target |
|---|---|
| Percentage of classification decisions with a complete, immutable log entry | 100% |
| Percentage of classification records that include the rule library version used | 100% |
| Percentage of manually-resolved AMBIGUOUS classifications that include human classifier identity and timestamp | 100% |
| Authorized users able to locate the classification record for any given event within 2 minutes using log query filters | 100% of test cases |

### Operational Reliability

| Criterion | Target |
|---|---|
| Unresolved AMBIGUOUS events re-escalated within one configured escalation window of the response deadline | 100% |
| HIGH_IMPACT events successfully forwarded to evaluation engine queue (no silent drop) | 100% |
| Classifier availability during active development hours | ≥ 99.5% |

### Configuration & Governance

| Criterion | Target |
|---|---|
| Authorized architects can view current active rule library version and all configurable thresholds without engineering assistance | Verifiable in demo |
| Threshold configuration changes take effect on new events without a system deployment | Verifiable in demo |
| Time for an authorized architect to update a classification threshold and confirm it is active | ≤ 5 minutes |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-TC-01 | HIR-001 through HIR-005 and CC-001 through CC-003 are fully defined, documented, and ready to be encoded into the rule library at the time this feature is implemented | If rules are not yet defined, the classifier cannot be built; rule design becomes a prerequisite workstream |
| A-TC-02 | Each trigger source (GitLab, SDD Spec-kit, Claude Code) delivers events with a stable, structured payload that includes sufficient attributes to evaluate all applicable rules deterministically | Unstable or inconsistently structured payloads will increase the AMBIGUOUS classification rate beyond acceptable targets |
| A-TC-03 | GitLab delivers a unique, stable event identifier with each webhook payload that can be used for duplicate detection | Without a stable event identifier, deduplication requires alternative event fingerprinting logic |
| A-TC-04 | The configured notification channel for AMBIGUOUS escalations is the same team communication channel already in use for the project (per PRD Assumption A-09); no new notification integration is required | If no notification channel is configured, escalation delivery fails silently — a critical gap |
| A-TC-05 | "Authorized architect" for manual classification purposes refers to the role defined in the project constitution (Enterprise Architecture Guild members); the classifier trusts the identity provided by the notification channel's response mechanism | If the response mechanism does not include identity verification, the human classifier identity field in classification records may be unreliable |
| A-TC-06 | Classification is a stateless operation — the outcome depends only on the event's attributes and the current rule library, not on the history of previous events | Stateful classification (e.g., "this team has submitted three PRs this week already") would require a significantly different architecture |
| A-TC-07 | The event queue guarantees at-least-once delivery; the classifier is responsible for deduplication using the source event identifier | If the queue provides exactly-once delivery guarantees, deduplication logic in the classifier is still required as a defense-in-depth measure |
| A-TC-08 | Rule evaluation for a single event is computationally lightweight — all HIR and CC rules can be evaluated against a single event's attributes without requiring external data lookups at classification time | If rule evaluation requires querying external systems (e.g., looking up repository history to count affected components), classification latency and availability risks increase significantly |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Rule authoring or rule design** — This feature applies the defined HIR and CC rules; it does not define what those rules are, establish their thresholds from scratch, or recommend new rules. Rule definition is an enterprise architecture governance activity.

2. **Evaluation engine logic** — The classifier's responsibility ends at the queue handoff. What the evaluation engine does with a HIGH_IMPACT event is outside this feature's boundary.

3. **ADR generation** — The classifier has no knowledge of or responsibility for ADR content, structure, or publication.

4. **Machine-learning-based or probabilistic classification** — Per PRD Assumption A-06 and project constitution Principle 5, classification is rule-based and deterministic. ML-based impact scoring is not in scope for v1.

5. **Per-project classification ruleset overrides** — All connected projects share the same HIR and CC ruleset. Project-specific rule variants are explicitly out of scope per PRD Out of Scope item 3.

6. **Historical event re-classification** — The classifier processes events from activation forward. Retroactive re-evaluation of events received before a rule library update is not in scope.

7. **Classification appeal by developers** — Developers cannot contest a ROUTINE classification through this feature. Rule updates by authorized architects are the appropriate channel for systemic misclassifications.

8. **GitLab label mutation or PR status updates** — The classifier does not write back to GitLab. Label changes, approval states, or PR comments triggered by classification are out of scope for this feature (handled downstream by the evaluation engine or ADR publisher).

9. **Non-GitLab, non-SDD, non-Claude Code event sources** — Events from GitHub, Bitbucket, Jira, or any other tool are out of scope. Events from unknown sources are rejected, not classified.

10. **Real-time classification during active developer sessions** — Classification responds to committed artifacts (saved specs, submitted PRs, completed Claude Code decision signals). Inline classification during a developer's active editing session is not in scope.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-TC-001 | What is the maximum elapsed time from event receipt to classification output before an event defaults to AMBIGUOUS? This directly determines the classifier's latency SLA and whether classification can serve as a synchronous gate in CI/CD pipelines. | **[NEEDS CLARIFICATION]** If classification must complete within seconds to serve as a CI gate, the system must guarantee near-instant rule evaluation; if the bound is minutes, async processing with a generous queue is acceptable | Enterprise Architect + Engineering Manager (maps to PRD OQ-001) |
| OQ-TC-002 | When an authorized architect provides a manual classification for an AMBIGUOUS event, is the response delivered by replying directly in the notification channel (e.g., a chat message), through a dedicated UI, or through a structured API call? | **[NEEDS CLARIFICATION]** The response mechanism determines how human classifier identity is verified and recorded; an unverified channel response (e.g., free-text chat) has lower identity assurance than an authenticated API call | Enterprise Architect + DevOps Engineer |
| OQ-TC-003 | Should simultaneous HIGH_IMPACT classifications from the same GitLab PR (e.g., from both the SDD spec creation and the PR event triggered by the same commit) be merged into a single evaluation, or processed as two independent evaluations producing two ADRs? | **[NEEDS CLARIFICATION]** Merging requires the classifier to detect co-occurrence and coordinate event grouping, which is significantly more complex; two independent ADRs is simpler but may create Confluence duplication and confusion for the developer | Enterprise Architect + Senior Developer |

---

*Specification prepared following Spec Kit `speckit.specify` methodology. All assumptions documented above are subject to revision upon stakeholder review. Open questions must be resolved before technical design of this feature begins.*