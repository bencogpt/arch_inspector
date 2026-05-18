# Feature Specification: Confluence ADR Writer

**Feature ID:** FEAT-CONF-ADR-001
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect generates Architecture Decision Records automatically when high-impact decisions are detected. These ADRs have no value until they are durably stored in the organization's authoritative documentation system — Atlassian Confluence — and made accessible to architects, developers, auditors, and managers. Without reliable, structured publication, the agent's evaluations exist only in transient memory: invisible, unsearchable, and unauditable.

The problem is compound: Confluence publication is not merely a write operation. It must enforce a specific governance constraint — **ADRs are immutable once published** — meaning the system must prevent overwrites on ADR body content while still permitting formal amendment through new superseding records. Additionally, Confluence is an external dependency that will periodically be unavailable; publication must survive outages without losing ADRs or creating duplicate records.

### Why This Feature Matters Now

The entire audit and compliance value of Agent Architect depends on this feature. An ADR that is not in Confluence does not exist for governance purposes. Taylor (Technical Auditor) cannot demonstrate traceability without published records. Alex (Enterprise Architect) cannot confirm that standards are being enforced. The violation register is incomplete without Confluence page references.

Three constraints make this feature non-trivial:

1. **The immutability constraint** (from the Project Constitution, Principle 6) requires create-only operations on ADR page bodies — edit operations on published ADRs are forbidden. The system must enforce this programmatically, not by convention.
2. **The reliability constraint** requires that a Confluence outage never causes an ADR to be permanently lost — publication must be queued and retried.
3. **The idempotency constraint** requires that retrying a failed publication never produces duplicate ADR pages in Confluence.

This feature is the publication and persistence layer that makes all upstream agent work meaningful.

---

## Functional Requirements

### Core Publication

**FR-001** — The system shall publish a generated ADR as a new page in the designated Confluence space when an ADR is ready for publication and the target space is reachable.

**FR-002** — Every published ADR page shall contain all mandatory ADR template sections as defined by the enterprise ADR template: Title, Status, Context, Decision, Consequences, Alternatives Considered, Related Decisions, Skills Library Version, and Source Artifact Reference.

**FR-003** — The system shall create a unique Confluence page for each ADR using the system-assigned ADR identifier as the canonical page title anchor, such that two ADRs can never occupy the same page location.

**FR-004** — The system shall organize ADR pages within Confluence according to a configurable page hierarchy. The default hierarchy shall be: Space → Project → Year → ADR Status. Authorized architects shall be able to reconfigure the hierarchy without a system deployment.

**FR-005** — The system shall embed the ADR identifier, the triggering source artifact reference (spec ID, PR URL, or Claude session ID), the evaluation timestamp, and the skills library version on every published ADR page as structured metadata, separate from the human-readable page body.

**FR-006** — The system shall set the Confluence page label(s) on every ADR to reflect the ADR's current status (e.g., `adr-accepted`, `adr-blocked`, `adr-violation-pending`) so that ADRs are filterable by status within Confluence.

### Immutability Enforcement

**FR-007** — The system shall never modify the body content of a previously published ADR page. Once an ADR page body is written to Confluence, no subsequent operation by this system shall alter it.

**FR-008** — The system shall detect when an ADR identifier already has a corresponding published Confluence page before attempting publication. If a matching page exists, the system shall treat the event as a duplicate and record it in the activity log without creating a new page or modifying the existing one.

**FR-009** — When a decision revision results in a new ADR that supersedes an existing ADR, the system shall create a new Confluence page for the new ADR. The new ADR page shall contain a `supersedes` reference linking to the original ADR page. The system shall add a `superseded-by` notice to the **metadata region only** of the original ADR page — the body content of the original page shall remain unmodified.

**FR-010** — The system shall maintain an internal publication registry that records every ADR identifier and its corresponding Confluence page URL. This registry is the authoritative source for duplicate detection and supersession linking, independent of Confluence availability.

### Queuing and Retry on Unavailability

**FR-011** — When Confluence is unreachable at the time an ADR is ready for publication, the system shall place the ADR publication task in a durable queue. The ADR shall not be discarded, and no error shall be surfaced to the triggering developer at this stage.

**FR-012** — The system shall retry queued publication tasks at configurable intervals until publication succeeds or a configurable maximum retry count is reached. Default retry behavior shall be documented as a starting configuration.

**FR-013** — If the maximum retry count is reached without a successful publication, the system shall escalate: it shall notify designated stakeholders (configurable per project) that an ADR publication has failed and requires attention, and it shall retain the ADR in the queue for manual retry by an authorized operator.

**FR-014** — A queued ADR shall never be silently dropped. An ADR remains in the queue until one of three conditions is met: (a) publication succeeds, (b) an authorized operator explicitly discards it with a recorded justification, or (c) the queue retention period expires (configurable, defaulting to a value sufficient for enterprise audit purposes — see OQ-001).

**FR-015** — The system shall notify designated stakeholders if an ADR publication is delayed beyond a configurable time threshold after the original generation timestamp. This notification shall identify the specific ADR, its current queue status, and the number of retry attempts made.

**FR-016** — When a queued ADR is successfully published after one or more retry attempts, the published Confluence page shall record both the original ADR generation timestamp and the actual Confluence publication timestamp as distinct, labeled fields. These two timestamps shall never be conflated.

### Logging

**FR-017** — Every publication attempt — successful or failed — shall produce a structured log entry containing: ADR identifier, target Confluence space and page path, attempt timestamp, outcome (success / failure reason), retry attempt number, and the identity of the system actor initiating the write.

**FR-018** — Log entries for publication attempts shall be written before the attempt is made (intent log) and after the attempt completes (outcome log), such that a system failure mid-attempt produces an intent log entry without an outcome entry — which is itself a detectable anomaly.

**FR-019** — Duplicate detection events (FR-008) shall be logged with the same structure as publication attempts, with outcome recorded as `DUPLICATE_DETECTED — NO ACTION TAKEN`.

**FR-020** — The publication log shall be queryable by ADR identifier, Confluence space, time range, and outcome type, so that operators can reconstruct the complete publication history of any ADR.

**FR-021** — Log entries shall be immutable once written. No process within this system shall delete or modify a publication log entry.

### Status and Metadata Updates

**FR-022** — When an ADR's status changes (e.g., from `BLOCKED` to `ACCEPTED_WITH_VIOLATIONS` following an architect override), the system shall update the Confluence page label(s) to reflect the new status. This label update is explicitly permitted as it operates on page metadata, not the page body content.

**FR-023** — The `superseded-by` notice added to the metadata region of an original ADR page (per FR-009) shall contain: the superseding ADR identifier, the date of supersession, and the reason for supersession. This is the only permitted write to a previously published ADR page.

---

## User Stories

### Epic: Reliable ADR Publication

**US-CONF-001** *(P1)*
As **Taylor (Technical Auditor)**, I want every generated ADR to appear in Confluence automatically so that I can locate and reference any architectural decision during a compliance audit without chasing developers for documentation.

**US-CONF-002** *(P1)*
As **Alex (Enterprise Architect)**, I want published ADRs to be immutable so that I can trust that what I see in Confluence today is exactly what was recorded at the time of the decision — no silent revisions, no retroactive edits.

**US-CONF-003** *(P1)*
As **Sam (Engineering Manager)**, I want ADR publication failures to surface as notifications rather than silent drops so that I know when an ADR is pending and can follow up before an audit gap exists.

**US-CONF-004** *(P1)*
As **Taylor (Technical Auditor)**, I want the publication timestamp and the decision timestamp to be distinct fields on every ADR so that audit timelines accurately reflect when a decision was made versus when it was recorded.

**US-CONF-005** *(P2)*
As **Alex (Enterprise Architect)**, I want ADRs to be organized in Confluence by project, year, and status so that I can navigate the ADR library without relying on search alone.

**US-CONF-006** *(P2)*
As **Jordan (Senior Developer)**, I want to know when my ADR has been successfully published to Confluence so that I can confirm the decision has been formally recorded without manually checking Confluence.

**US-CONF-007** *(P2)*
As **Alex (Enterprise Architect)**, I want superseded ADRs to remain visible in Confluence with a clear link to their replacement so that the evolution of a decision is traceable — not just the current state.

**US-CONF-008** *(P2)*
As **Sam (Engineering Manager)**, I want to query the publication log for all ADRs that failed publication within a given time range so that I can identify systemic Confluence reliability issues before they affect audit coverage.

**US-CONF-009** *(P3)*
As **Alex (Enterprise Architect)**, I want to configure the Confluence page hierarchy for ADRs without a system deployment so that I can adapt the organization as the project portfolio grows.

**US-CONF-010** *(P3)*
As **Morgan (DevOps Engineer)**, I want queued ADR publications to retry automatically after Confluence is restored so that I do not need to manually trigger re-publication after a planned maintenance window.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Successful First-Time ADR Publication

**Story Reference:** US-CONF-001, US-CONF-004, US-CONF-005

> **Given** the agent has generated a complete ADR for a compliant high-impact decision
> **And** Confluence is reachable
> **When** the publication task is executed
> **Then** a new Confluence page is created in the configured hierarchy, the page contains all mandatory ADR template sections, the page label is set to `adr-accepted`, and both the decision timestamp and the publication timestamp are recorded as distinct labeled fields on the page.

**Verification:**
- Confluence page exists in the correct hierarchy location
- All mandatory template sections are present and non-empty
- Page label is `adr-accepted`
- Decision timestamp and publication timestamp are both present as separate labeled fields
- Page title contains the ADR identifier
- Activity log contains a success outcome entry for this ADR

---

### Scenario 2: Duplicate Publication Attempt Is Blocked

**Story Reference:** US-CONF-002

> **Given** an ADR with identifier `ADR-0042` has already been published to Confluence
> **When** a duplicate publication attempt is made for `ADR-0042` (e.g., due to a retry of an already-successful task)
> **Then** no new Confluence page is created, the existing page is not modified in any way, and the event is logged as `DUPLICATE_DETECTED — NO ACTION TAKEN`.

**Verification:**
- Confluence contains exactly one page for `ADR-0042` before and after the duplicate attempt
- The existing page body is byte-for-byte identical before and after the duplicate attempt
- Activity log contains a `DUPLICATE_DETECTED` entry with the ADR identifier and timestamp
- No stakeholder notification is sent for a routine duplicate detection

---

### Scenario 3: Confluence Unavailable — Queue and Retry

**Story Reference:** US-CONF-003, US-CONF-010, FR-011–FR-016

> **Given** an ADR is ready for publication
> **And** Confluence is unreachable at the time of the first publication attempt
> **When** the publication task executes
> **Then** the ADR is placed in the durable publication queue, the attempt is logged as `FAILURE — CONFLUENCE_UNREACHABLE`, and the developer who triggered the evaluation does not receive an error notification at this stage.

> **And when** Confluence becomes reachable again within the retry window
> **Then** the queued publication task retries automatically, the ADR is published successfully, and the published page records both the original generation timestamp and the actual publication timestamp as distinct fields.

**Verification:**
- No ADR data is lost during the unavailability window
- The published page contains two distinct, labeled timestamps (generation and publication)
- Activity log shows the full retry history: each attempt, its timestamp, and its outcome
- A single ADR page exists in Confluence (not one per retry attempt)
- Jordan receives a publication success notification after the delayed publication

---

### Scenario 4: Publication Delay Threshold Exceeded — Stakeholder Notification

**Story Reference:** US-CONF-003, FR-015

> **Given** an ADR was generated at time T
> **And** Confluence has been unreachable for longer than the configured notification threshold
> **When** the threshold is crossed
> **Then** designated stakeholders (Sam and Alex, as configured for the project) receive a notification identifying the specific ADR, its current queue status, and the count of retry attempts made.

**Verification:**
- Notification is sent at or within a reasonable margin of the configured threshold
- Notification contains the ADR identifier, the generation timestamp, the queue status, and the retry count
- Notification is not repeated for the same ADR on every subsequent retry (throttled to one notification per threshold crossing unless the threshold is re-crossed after a reset)
- Activity log records the notification dispatch

---

### Scenario 5: ADR Supersession — Original Page Is Not Body-Edited

**Story Reference:** US-CONF-002, US-CONF-007, FR-009

> **Given** `ADR-0042` is published in Confluence with status `adr-accepted`
> **And** a revised decision triggers the generation of `ADR-0043` which formally supersedes `ADR-0042`
> **When** `ADR-0043` is published
> **Then** a new Confluence page is created for `ADR-0043` containing a `supersedes: ADR-0042` reference, AND the body content of `ADR-0042`'s Confluence page is unchanged, AND a `superseded-by: ADR-0043` notice is added to the metadata region of `ADR-0042`'s page only.

**Verification:**
- `ADR-0043` exists as a separate Confluence page
- `ADR-0043` page contains a link to `ADR-0042`
- `ADR-0042` page body content is identical before and after supersession
- `ADR-0042` page metadata region contains the `superseded-by` notice with ADR identifier, date, and reason
- Both pages are discoverable via Confluence navigation within the configured hierarchy
- Activity log records the supersession event with both ADR identifiers

---

### Scenario 6: ADR Status Change Updates Labels Without Touching Body

**Story Reference:** FR-022, US-CONF-002

> **Given** `ADR-0099` is published in Confluence with label `adr-blocked`
> **And** an architect provides an override, changing the ADR status to `ACCEPTED_WITH_VIOLATIONS`
> **When** the system processes the status change
> **Then** the Confluence page label is updated from `adr-blocked` to `adr-violation-pending`, and the body content of the page is not modified.

**Verification:**
- Confluence page label reflects the new status
- Page body content is byte-for-byte identical before and after the label update
- Activity log records the label update as a distinct event type (not a publication event)

---

### Scenario 7: Maximum Retry Count Reached — Escalation

**Story Reference:** US-CONF-003, FR-013

> **Given** an ADR has been in the publication queue
> **And** the system has exhausted the configured maximum retry count without a successful publication
> **When** the final retry fails
> **Then** the ADR remains in the queue in a `ESCALATED` state, designated stakeholders are notified that the ADR requires manual operator intervention, and no further automatic retries occur until an operator takes action.

**Verification:**
- ADR is not discarded
- Stakeholder notification contains the ADR identifier, total retry count, and instructions for manual retry
- Activity log records the escalation event
- No further automatic retry attempts occur after escalation without explicit operator action
- An authorized operator can trigger a manual retry, which resets the retry counter and resumes the automatic retry cycle

---

### Scenario 8: Publication Log Is Queryable

**Story Reference:** US-CONF-008, FR-020

> **Given** the publication log contains entries for ADRs across multiple projects and time periods
> **When** Sam queries the log for all ADRs with outcome `FAILURE` in the previous 7 days for Project X
> **Then** the query returns all matching log entries with ADR identifier, target page path, failure reason, and retry count.

**Verification:**
- Query returns only entries matching all specified filters (time range, project, outcome)
- Each returned entry contains all mandatory log fields (FR-017)
- Query completes within a time acceptable for operational use [NEEDS CLARIFICATION — see OQ-001]
- No entries are omitted due to the immutability of logs (FR-021)

---

## Success Criteria

### Publication Coverage

| Metric | Target |
|---|---|
| Percentage of generated ADRs successfully published to Confluence within the configured latency SLA | ≥ 99% |
| Percentage of queued ADRs that are successfully published once Confluence is restored | 100% |
| Number of ADRs silently lost (not published, not queued, not escalated) | 0 |

### Immutability Compliance

| Metric | Target |
|---|---|
| Number of ADR body edits performed on previously published Confluence pages by this system | 0 |
| Number of duplicate ADR pages created in Confluence for the same ADR identifier | 0 |
| Percentage of superseded ADRs where the original page body remains unmodified | 100% |

### Reliability and Recovery

| Metric | Target |
|---|---|
| Time from Confluence restoration to successful publication of the oldest queued ADR | Within the configured retry interval |
| Percentage of Confluence outage scenarios where stakeholders are notified before the audit gap threshold is reached | 100% |
| Percentage of publication events (success and failure) that appear in the structured log | 100% |

### Audit Readiness

| Metric | Target |
|---|---|
| Percentage of published ADR pages that contain both a distinct generation timestamp and a distinct publication timestamp | 100% |
| Time for Taylor (Technical Auditor) to locate any specific ADR in Confluence by project and date | ≤ 2 minutes |
| Percentage of ADRs where the Confluence page label accurately reflects the current ADR status | 100% |

### Operational Transparency

| Metric | Target |
|---|---|
| Percentage of publication log queries that return complete, accurate results (validated against test data) | 100% |
| Number of publication events that generate an intent log entry without a corresponding outcome log entry and are not escalated | 0 |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-CONF-01 | The organization's Confluence instance has REST API access enabled for the designated service account, including page creation and label management permissions in the target space | Without API access, this feature cannot function at all |
| A-CONF-02 | A dedicated Confluence service account exists or will be created for Agent Architect; personal user credentials are never used for automated publication | If no service account is provisioned, credential management becomes a security concern |
| A-CONF-03 | The enterprise ADR template is already defined and approved; this feature adopts the template structure, it does not design it | If the template is not finalized, the mandatory sections (FR-002) cannot be determined |
| A-CONF-04 | The "metadata region" of a Confluence page — used for the `superseded-by` notice (FR-009, FR-023) — is implemented as a dedicated page property or a clearly demarcated, labeled section at the top or bottom of the page, distinct from the main ADR body | If no structural separation exists between metadata and body, the immutability constraint (FR-007) cannot be reliably enforced for the `superseded-by` notice |
| A-CONF-05 | Confluence page labels (tags) are writable by the service account and are not considered part of the page body content for purposes of the immutability constraint | If labels are classified as body content, status updates (FR-022) conflict with FR-007 |
| A-CONF-06 | The durable publication queue is backed by infrastructure that survives agent process restarts; queued ADRs are not stored solely in-memory | In-memory queuing means ADRs are lost if the agent process crashes |
| A-CONF-07 | Stakeholder notification (FR-015, FR-022) is delivered through an existing communication channel already integrated with the organization's tooling; this feature produces the notification content but does not build the notification transport | If no notification channel is integrated, stakeholders receive no alerts on delays or failures |
| A-CONF-08 | "Configurable" parameters (hierarchy, retry intervals, thresholds, stakeholders) are managed through the versioned YAML configuration established in the Project Constitution; changes do not require code deployments | If configuration changes require deployments, the "without a system deployment" requirements (FR-004, FR-012) cannot be met |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Editing published ADR page bodies** — The immutability constraint is absolute. This feature never modifies the body content of a published ADR. All revisions to a decision produce a new superseding ADR.
2. **Confluence page deletion** — This feature creates pages; it does not delete them. Removing an ADR from Confluence is a manual action requiring explicit human authorization outside this system.
3. **Non-Confluence documentation targets** — Publication to Notion, SharePoint, Backstage, Confluence alternatives, or any documentation platform other than Atlassian Confluence is not in scope.
4. **Confluence space or page hierarchy creation** — The target Confluence space and its root structure must be pre-created by an administrator. This feature publishes pages within an existing hierarchy; it does not create the space itself.
5. **ADR content generation** — This feature receives a completed ADR from the ADR Generator module and publishes it. The evaluation, compliance assessment, and ADR content authoring are performed upstream by separate modules.
6. **Real-time synchronization of Confluence content back to the agent** — This feature writes to Confluence; it does not read from or sync with Confluence page content after publication.
7. **Confluence user permissions management** — Access control for who can read or view ADR pages in Confluence is managed by Confluence administrators; this feature does not configure or modify Confluence space or page permissions.
8. **Bulk historical publication** — Publishing ADRs for decisions made before Agent Architect was activated (historical backfill) is explicitly out of scope per PRD constraint.
9. **Notification transport implementation** — This feature produces notification content and triggers the notification event; the transport mechanism (email, Slack, Teams, etc.) is owned by existing organizational integrations.
10. **ADR content validation beyond structure** — This feature verifies that all mandatory template sections are present before publishing; it does not re-evaluate the quality, accuracy, or completeness of the decision content within those sections.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-001 | What is the maximum acceptable elapsed time between ADR generation and Confluence publication for the non-delayed (Confluence available) case? The answer determines whether the publication step is a synchronous blocker in the evaluation pipeline or operates as a background task with its own SLA. This also sets the threshold for delay notifications (FR-015) and the log query performance expectation. | **[NEEDS CLARIFICATION]** Determines pipeline architecture for the publication step and the notification threshold default value | Enterprise Architect + Engineering Manager |
| OQ-002 | What is the maximum duration that an ADR may remain in the publication queue before the organization considers it an audit gap? This determines the escalation threshold (FR-013), the queue retention period (FR-014), and the stakeholder notification delay threshold (FR-015). | **[NEEDS CLARIFICATION]** Directly sets three configurable default values and determines whether a Confluence outage of N hours is an audit concern or an operational inconvenience | Technical Auditor + Legal/Compliance |
| OQ-003 | Is the "metadata region" of the ADR Confluence page a Confluence page property (structured key-value metadata stored separately from the page body by Confluence itself), or is it a visually distinct section within the page body (e.g., a clearly labeled info panel at the top of the page)? This determines how FR-007 (body immutability) and FR-009 (superseded-by notice) can coexist without contradiction. | **[NEEDS CLARIFICATION]** If Confluence page properties are used, the superseded-by notice is stored outside the body and immutability is cleanly preserved. If an in-body section is used, a precise definition of "body content" must be agreed upon and enforced | Enterprise Architect + Technical Auditor |

---

*Document prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented and subject to stakeholder review. Open questions OQ-001, OQ-002, and OQ-003 must be resolved before this feature transitions to technical design.*