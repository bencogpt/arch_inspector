# Feature Specification: Webhook Ingestion Gateway

**Document ID:** SPEC-AGENT-ARCH-WIG-001
**Status:** Draft
**Version:** 1.0
**Parent PRD:** PRD-AGENT-ARCH-001
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect's value is entirely contingent on reliably receiving trigger events from external systems — GitLab pull requests, SDD spec artifacts, and Claude Code sessions. These external systems deliver events via webhooks: short-lived HTTP calls that expect an immediate acknowledgment. If the receiving system does not respond quickly enough, the sending system declares the delivery failed and either retries indefinitely, drops the event, or marks the integration as broken.

Simultaneously, unauthenticated webhook endpoints are a critical attack surface. An adversary who can inject fabricated events into Agent Architect can cause fraudulent ADRs to be published to Confluence, suppress legitimate violation flags, or trigger denial-of-service conditions in the evaluation pipeline — all without needing access to GitLab or SDD directly.

The Webhook Ingestion Gateway addresses both problems at the system's front door: it is the single, hardened entry point through which all external trigger events must pass before any evaluation work begins.

### Why This Feature Matters Now

Three constraints from the project constitution converge to make this feature the mandatory foundation before any other Agent Architect capability can be built:

1. **The 30-second webhook constraint** (Constitution §3.2) requires that the agent respond to webhook calls immediately using an async job queue — the gateway is the mechanism that enables this decoupling.
2. **HMAC signature verification** (Constitution §3.4) is a non-negotiable security requirement for all webhook payloads — no trigger may be processed without it.
3. **Trigger classification logic** depends on receiving a well-structured, validated event payload — garbage in produces garbage architectural evaluations. The gateway is the quality checkpoint that ensures downstream stages receive trustworthy inputs.

No other Agent Architect feature can be safely or correctly built until this gateway exists. It is the prerequisite for the Trigger Classifier, the Evaluation Engine, and the ADR Generator.

---

## Functional Requirements

### Ingestion & Response

**FR-WIG-001** — The gateway shall accept webhook event payloads from all configured trigger sources (GitLab and SDD) at a single, dedicated ingestion endpoint.

**FR-WIG-002** — Upon receiving any webhook request, the gateway shall return an acknowledgment response to the caller within a timeframe that satisfies the sending system's timeout window, regardless of downstream processing time. The caller receives confirmation of receipt — not confirmation of evaluation.

**FR-WIG-003** — The acknowledgment response shall convey that the event has been received and queued, without disclosing any information about evaluation status, queue depth, or internal processing state.

**FR-WIG-004** — The gateway shall accept events from multiple trigger source types and correctly identify the source type from each incoming request.

**FR-WIG-005** — The gateway shall assign a unique, immutable ingestion identifier to every accepted event at the moment of receipt. This identifier shall be included in the acknowledgment response and shall persist with the event through all downstream stages.

### Signature Verification

**FR-WIG-006** — The gateway shall verify the cryptographic signature of every incoming webhook payload before any further processing occurs. Events that fail signature verification shall be rejected and never enqueued.

**FR-WIG-007** — Signature verification shall use the HMAC mechanism as specified in the project constitution (§3.4). Each configured trigger source shall have its own independent signing secret.

**FR-WIG-008** — Events with missing signature headers shall be rejected with the same treatment as events with invalid signatures — they shall not be enqueued and shall not trigger evaluation.

**FR-WIG-009** — Rejection due to signature failure shall not reveal to the caller the reason for rejection beyond a generic invalid request response. Detailed rejection reasons shall be recorded only in the agent's internal audit log, not in the response body.

**FR-WIG-010** — The gateway shall not short-circuit signature verification for any event, regardless of source IP, source type, or event content. There are no trusted-by-default sources.

### Event Queuing

**FR-WIG-011** — Every event that passes signature verification shall be placed into a durable event queue before the acknowledgment response is sent. "Durable" means the event survives a gateway process restart.

**FR-WIG-012** — The event placed on the queue shall contain: the raw, unmodified payload as received; the identified source type; the assigned ingestion identifier; the verified timestamp of receipt; and the source-type label.

**FR-WIG-013** — The gateway shall not modify, parse, interpret, or evaluate the payload content during ingestion. Payload interpretation is the responsibility of downstream components. The gateway is a trusted transport layer, not an analysis layer.

**FR-WIG-014** — The queue shall be accessible to the Trigger Classifier component and only to the Trigger Classifier component. No other component shall read directly from the ingestion queue.

**FR-WIG-015** — If the queue is unavailable at the moment of event receipt, the gateway shall reject the request with a service-unavailable response and log the failure. Events shall not be silently dropped or buffered in-memory as a substitute for durable queuing.

### Multi-Source Support

**FR-WIG-016** — The gateway shall support concurrent ingestion from all configured trigger sources simultaneously without events from one source delaying or interfering with events from another source.

**FR-WIG-017** — Each trigger source type shall have independently configurable signing secrets and independently configurable ingestion channels, such that rotating the secret for one source does not affect others.

**FR-WIG-018** — The gateway shall support addition of new trigger source types through configuration changes alone, without requiring changes to gateway behavior logic (consistent with Constitution Principle 2 and NFR-007 of the PRD).

### Duplicate Detection

**FR-WIG-019** — The gateway shall detect and suppress duplicate event deliveries. A duplicate is defined as an event from the same source with the same source-assigned event identifier received within a configurable deduplication window.

**FR-WIG-020** — When a duplicate event is detected, the gateway shall return the same acknowledgment response as for a new event (to prevent the sending system from retrying indefinitely) but shall not enqueue the duplicate. The suppression shall be recorded in the audit log.

### Observability & Audit

**FR-WIG-021** — Every gateway transaction — whether accepted, rejected, or suppressed — shall be logged as a structured audit event containing: event source type, ingestion identifier (or rejection identifier if unassigned), outcome (accepted / rejected-invalid-signature / rejected-missing-signature / suppressed-duplicate / rejected-queue-unavailable), and receipt timestamp.

**FR-WIG-022** — The audit log shall record rejection events without logging the payload content of rejected requests. Payload content from failed verification attempts must not be persisted.

**FR-WIG-023** — The gateway shall expose a health status indicator that reflects its current operational state and the operational state of its connection to the event queue, without disclosing secrets or internal configuration.

**FR-WIG-024** — The gateway shall emit metrics sufficient to track: total events received per source type per time period, acceptance rate, rejection rate by rejection reason, duplicate suppression rate, and queue write latency.

---

## User Stories

### Epic: Reliable Trigger Ingestion

**US-WIG-001** *(P1)*
As **Morgan (DevOps Engineer)**, I want GitLab to receive an immediate acknowledgment for every webhook it sends to Agent Architect so that GitLab never marks the Agent Architect integration as broken due to timeout failures, and pipeline behavior is unaffected.

**US-WIG-002** *(P1)*
As **Alex (Enterprise Architect)**, I want every webhook event to be cryptographically verified before it enters the evaluation pipeline so that no fabricated or tampered trigger can cause a fraudulent ADR to be published to Confluence.

**US-WIG-003** *(P1)*
As **Taylor (Technical Auditor)**, I want a complete, immutable record of every event the gateway received — accepted or rejected — so that I can demonstrate to auditors that no event was silently dropped and no unverified input was processed.

**US-WIG-004** *(P2)*
As **Morgan (DevOps Engineer)**, I want signature secrets to be rotatable per trigger source independently so that a secret rotation for GitLab does not require simultaneous coordination with the SDD integration team.

**US-WIG-005** *(P2)*
As **Morgan (DevOps Engineer)**, I want GitLab's retry deliveries of the same event to be safely absorbed without causing duplicate evaluations so that transient network failures between GitLab and the gateway do not produce duplicate ADRs in Confluence.

**US-WIG-006** *(P2)*
As **Alex (Enterprise Architect)**, I want the gateway to continue operating and queuing events even during periods of high concurrent trigger volume so that a burst of PR submissions during a sprint deadline does not cause Agent Architect to miss evaluations.

**US-WIG-007** *(P3)*
As **Morgan (DevOps Engineer)**, I want to be able to add a new webhook trigger source through configuration alone so that onboarding new teams or new SDD source systems does not require a gateway code change or redeployment.

**US-WIG-008** *(P3)*
As **Sam (Engineering Manager)**, I want to know if the webhook gateway is unhealthy before my team's PRs are silently un-evaluated so that I can raise an incident before architectural decisions accumulate without review.

---

## User Scenarios & Acceptance Criteria

### Scenario WIG-1: Valid GitLab PR Webhook Is Accepted and Queued

**Story Reference:** US-WIG-001, US-WIG-002

> **Given** GitLab is configured with a valid signing secret for the Agent Architect endpoint
> **When** GitLab delivers a PR event webhook with a correct HMAC signature
> **Then** the gateway responds with a receipt acknowledgment before the GitLab webhook timeout elapses, assigns the event a unique ingestion identifier, places the raw payload on the durable queue, and records an acceptance audit entry.

**Verification:**
- Gateway response is received by GitLab within the webhook timeout window
- Response body contains the assigned ingestion identifier
- Event appears on the queue with: raw payload intact, source type labeled, ingestion identifier attached, receipt timestamp recorded
- Audit log contains one entry for this event with outcome "accepted"
- GitLab does not mark the delivery as failed

---

### Scenario WIG-2: Webhook with Invalid Signature Is Rejected

**Story Reference:** US-WIG-002, US-WIG-003

> **Given** a request arrives at the gateway endpoint with a payload and a signature header that does not match the HMAC of the payload using the configured secret
> **When** the gateway processes the request
> **Then** the gateway rejects the request with a generic invalid request response, does not place any event on the queue, does not log the payload content, and records a rejection audit entry with reason "rejected-invalid-signature."

**Verification:**
- No event appears on the queue as a result of this request
- Response to caller is generic and does not indicate whether the secret or the payload was the problem
- Audit log contains one entry with outcome "rejected-invalid-signature," no payload content
- No downstream evaluation is triggered

---

### Scenario WIG-3: Webhook with Missing Signature Header Is Rejected

**Story Reference:** US-WIG-002, US-WIG-003

> **Given** a request arrives at the gateway endpoint with a valid-looking payload but with no signature header present
> **When** the gateway processes the request
> **Then** the gateway rejects the request identically to an invalid-signature rejection — generic response, no queue entry, rejection audit entry with reason "rejected-missing-signature," and no downstream processing.

**Verification:**
- Behavior is identical to Scenario WIG-2 from the caller's perspective
- Audit log distinguishes the reason code ("rejected-missing-signature" vs. "rejected-invalid-signature")
- No evaluation is initiated

---

### Scenario WIG-4: Duplicate Event Delivery Is Suppressed

**Story Reference:** US-WIG-005

> **Given** an event from GitLab with source-assigned event identifier `gl-evt-9912` was accepted and queued at time T
> **When** GitLab retries delivery of the same event (same source-assigned event identifier `gl-evt-9912`) at time T+45 seconds, within the configured deduplication window
> **Then** the gateway returns the same acknowledgment response as the original acceptance (so GitLab stops retrying), does not place a second entry on the queue, and records a suppression audit entry referencing the original ingestion identifier.

**Verification:**
- Queue contains exactly one entry for this event, not two
- GitLab receives an acknowledgment and does not retry further
- Audit log contains an entry with outcome "suppressed-duplicate" and a reference to the original ingestion identifier
- Only one ADR evaluation proceeds downstream

---

### Scenario WIG-5: Gateway Queue Unavailability Is Handled Safely

**Story Reference:** US-WIG-001, US-WIG-003

> **Given** the durable event queue is temporarily unavailable
> **When** a valid, signature-verified webhook event arrives at the gateway
> **Then** the gateway does not silently accept or buffer the event in memory, returns a service-unavailable response to the caller, logs the queue failure with the event's source type and receipt timestamp, and does not record the event as accepted in the audit log.

**Verification:**
- Caller receives a service-unavailable response, not an acceptance acknowledgment
- No entry on the queue (since it is unavailable)
- Audit log records the queue failure event
- The sending system (GitLab) will retry delivery based on its retry policy — this is the correct recovery path
- Zero events are silently lost; all loss events are auditable

---

### Scenario WIG-6: Concurrent Events from Multiple Sources Are Processed Independently

**Story Reference:** US-WIG-006

> **Given** the gateway is configured with both a GitLab source and an SDD source, each with their own signing secrets
> **When** a GitLab PR event and an SDD spec creation event arrive within the same second
> **Then** both events are independently verified against their respective secrets, both receive individual acknowledgment responses, both are placed on the queue with correct source-type labels, and neither event's processing delays the other.

**Verification:**
- Two distinct entries appear on the queue, each with the correct source-type label
- Each event has a distinct ingestion identifier
- Audit log contains two acceptance entries
- A failure in verifying one event (e.g., wrong secret for SDD) does not affect the processing of the other

---

### Scenario WIG-7: New Trigger Source Onboarded via Configuration

**Story Reference:** US-WIG-007

> **Given** a new SDD-compatible trigger source (e.g., a second SDD workspace) needs to be onboarded to Agent Architect
> **When** an authorized operator adds the new source's signing secret and source-type label to the gateway configuration and reloads configuration without restarting the gateway service
> **Then** the gateway begins accepting and verifying events from the new source, the existing GitLab and original SDD sources continue operating without interruption, and no code change is required.

**Verification:**
- Events from the new source are accepted after configuration reload
- Events from existing sources continue to be accepted with no errors
- No gateway redeployment was performed
- The new source appears in gateway health metrics

---

### Scenario WIG-8: Gateway Health Status Is Observable

**Story Reference:** US-WIG-008

> **Given** the gateway is running and its connection to the event queue is healthy
> **When** Sam's monitoring system queries the gateway health indicator
> **Then** the response indicates operational status and queue connectivity state without disclosing signing secrets, queue credentials, or payload content.

> **Given** the gateway's connection to the event queue is degraded
> **When** the health indicator is queried
> **Then** the response reflects the degraded state, and Sam's alerting system is able to detect and alert on this condition.

**Verification:**
- Health response contains at minimum: gateway operational status and queue connectivity status
- Response contains no secrets, credentials, or internal configuration values
- A degraded queue connection produces a distinct health state, not a healthy response

---

## Success Criteria

### Reliability

| Metric | Target |
|---|---|
| Percentage of valid, signature-verified events acknowledged within the webhook timeout window | 100% |
| Percentage of accepted events durably queued before acknowledgment is sent | 100% |
| Events silently dropped (no audit entry, no queue entry, no response) | 0 |

### Security

| Metric | Target |
|---|---|
| Percentage of events processed downstream without passing HMAC verification | 0% |
| Signature-rejected events that contain payload content in audit logs | 0 |
| Fabricated events (invalid signature) that reach the evaluation queue | 0 |

### Deduplication

| Metric | Target |
|---|---|
| Duplicate events (same source event identifier, within deduplication window) that produce a second queue entry | 0 |
| Legitimate retry deliveries (post-suppression) that cause GitLab to report a delivery failure | 0 |

### Observability

| Metric | Target |
|---|---|
| Percentage of gateway transactions (accepted, rejected, suppressed) with a corresponding structured audit log entry | 100% |
| Time for an authorized operator to locate all gateway activity for a specific event ingestion identifier | ≤ 2 minutes using the audit log |
| Gateway health status accurately reflects queue connectivity state | Discrepancy duration ≤ 30 seconds |

### Operability

| Metric | Target |
|---|---|
| New trigger source onboarding achieved via configuration change only (no code change) | ✅ Verified per Scenario WIG-7 |
| Independent secret rotation for one source while other sources remain active | ✅ Verified without interruption |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-WIG-01 | GitLab uses HMAC-SHA256 for its webhook signature scheme, which is its documented default | If a different algorithm is required, the signature verification behavior specification needs to reference the correct algorithm family |
| A-WIG-02 | GitLab sends a unique, source-assigned event identifier in each webhook delivery that is consistent across retry attempts for the same logical event — enabling deduplication | Without a stable source event identifier, deduplication must rely on payload hashing, which is a less reliable mechanism |
| A-WIG-03 | The SDD (BMAD/Spec-kit) package delivers trigger events via a webhook mechanism compatible with HMAC signature verification (consistent with A-03 in the PRD) | If SDD delivers events via a non-webhook mechanism (e.g., polling, file watch), a separate ingestion adapter is needed and this spec's scope expands |
| A-WIG-04 | The durable event queue is a managed infrastructure component outside the gateway's scope; the gateway depends on it but does not own it | If the queue must be designed and built as part of this feature, scope expands significantly |
| A-WIG-05 | The configured deduplication window default is 5 minutes — sufficient to cover typical GitLab retry intervals while not suppressing legitimately distinct events that happen to be identical in content | If retry intervals are longer than 5 minutes in the enterprise environment, the default window requires adjustment |
| A-WIG-06 | "Source type" identification is based on a configurable header value or endpoint path segment present in the incoming webhook request, set by the sending system at configuration time | If source type cannot be determined from request metadata, every source must use a distinct endpoint URL |
| A-WIG-07 | The Claude Code trigger source is out of scope for this gateway feature, as it is expected to use a different delivery mechanism (Constitution §Trigger Source 3 references session hooks rather than webhooks) | If Claude Code also uses webhooks, this spec should be amended to include it as a third source type |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Payload parsing or content evaluation** — The gateway transports events; it does not inspect, parse, or classify payload content. That responsibility belongs to the Trigger Classifier.
2. **Trigger classification logic** — Determining whether an event is high-impact or routine is a downstream concern; the gateway only validates authenticity and ensures delivery.
3. **Claude Code session hook ingestion** — Claude Code uses a session hook mechanism distinct from webhooks; its ingestion path is a separate feature (see Assumption A-WIG-07).
4. **Event queue design and implementation** — The durable queue is a dependency of this feature, not a deliverable of this feature.
5. **Dead-letter handling for events that fail downstream processing** — The gateway's responsibility ends at successful queue write; handling evaluation failures is the responsibility of the Trigger Classifier and Evaluation Engine.
6. **Replay of historical events** — The gateway processes live incoming events; requesting re-delivery of past events is an operational concern outside this feature's boundary.
7. **Rate limiting or throttling of legitimate sources** — While the gateway must handle concurrent load (FR-WIG-016), actively throttling or rate-limiting callers is out of scope for v1.
8. **Non-webhook trigger ingestion paths** — File-based, polling-based, or API-pull-based trigger ingestion mechanisms are not addressed here.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-WIG-001 | Does the enterprise's GitLab instance include a source-assigned event identifier that is stable across retry deliveries in its webhook payload schema? If not, what is the fallback deduplication strategy (payload hash vs. accept duplicates and rely on downstream idempotency)? **[NEEDS CLARIFICATION]** | Directly determines the deduplication mechanism; if no stable identifier exists, Scenario WIG-4 requires a revised acceptance approach | Morgan (DevOps) + GitLab admin |
| OQ-WIG-002 | What is the enterprise's maximum acceptable window between a gateway health degradation event (e.g., queue connectivity loss) and an alert reaching an on-call engineer? **[NEEDS CLARIFICATION]** | Determines whether the 30-second health discrepancy target in Success Criteria is achievable with existing monitoring infrastructure, or whether a dedicated alerting integration is required | Morgan (DevOps) + Sam (Engineering Manager) |
| OQ-WIG-003 | Are there enterprise security requirements (e.g., network-layer allowlisting, mutual TLS) that must be satisfied in addition to HMAC payload verification for the ingestion endpoint? **[NEEDS CLARIFICATION]** | Additional transport-layer security requirements could introduce new constraints on where and how the gateway endpoint can be hosted and reached | Alex (Enterprise Architect) + Security team |

---

## Quality Checklist

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] All requirements are testable and unambiguous
- [x] Success criteria are measurable and technology-agnostic
- [x] All mandatory sections completed
- [x] Maximum 3 [NEEDS CLARIFICATION] markers

---

*Document prepared following Spec Kit `speckit.specify` methodology. Governed by Project Constitution: Agent Architect v1.0.0. All assumptions are subject to revision upon stakeholder review. Open questions must be resolved before transitioning to technical design.*