# Feature Specification: Stakeholder Notifier

**Feature ID:** FEAT-NOTIFY-001
**Document Status:** Draft
**Version:** 1.0
**Parent PRD:** PRD-AGENT-ARCH-001
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context and Problem Being Solved

When Agent Architect publishes an ADR or detects an architectural violation, the decision exists in Confluence — but the people who need to act on it may not know it exists. Enterprise architectural governance fails not when records are missing, but when the right humans are not reached at the right moment.

Currently, team members must actively monitor Confluence or the violation register to discover new ADRs and violation flags. This passive discovery model breaks the governance loop: developers cannot remediate violations they have not seen, engineering managers cannot track risk they have not been alerted to, and architects cannot exercise oversight on critical blocks they have not been notified of.

The Stakeholder Notifier closes this loop by pushing actionable notifications to two channels already embedded in the development workflow — the GitLab PR thread where the decision originated, and a configurable per-project webhook endpoint that reaches the team's existing communication platform. It operates without blocking ADR publication and recovers gracefully from transient delivery failures with a single automated retry.

### Why This Feature Matters Now

Three conditions make this feature a prerequisite for Agent Architect delivering its governance value:

1. **ADRs in Confluence are invisible without active discovery.** The governance loop is only closed if stakeholders are reached proactively; Confluence page creation alone does not constitute notification.
2. **Violation response time is a measurable success criterion.** PRD success metrics require that stakeholders receive violation notifications within 15 minutes of a high-impact decision. Without an automated notifier, this target cannot be met.
3. **GitLab is already where developers are.** Routing feedback to the PR thread aligns with where developers are already reviewing work, minimizing context switching and maximizing the likelihood of prompt remediation.

---

## Functional Requirements

### Notification Dispatch — GitLab PR Comment

**FR-001** — When an ADR is published for a decision that originated from a GitLab PR trigger, the system shall post a comment on that PR containing: the ADR identifier, the ADR status (`Accepted`, `Accepted with Violations`, or `Blocked`), and a direct link to the published Confluence ADR page.

**FR-002** — When an ADR status is `Accepted with Violations`, the GitLab PR comment shall additionally list each detected violation by name, domain, and severity level.

**FR-003** — When an ADR status is `Blocked` due to a Critical violation, the GitLab PR comment shall be visually distinguishable from advisory comments (e.g., prefixed with a designated label) and shall explicitly state that the violation requires architect review before the ADR can be accepted.

**FR-004** — All GitLab PR comments posted by the notifier shall be labeled `[Agent Architect — Review]` to distinguish agent-authored comments from human reviewer comments, in accordance with the project constitution.

**FR-005** — When an ADR originates from a non-PR trigger (SDD spec creation or Claude Code session), no GitLab PR comment shall be attempted; notification shall route exclusively to the webhook endpoint.

**FR-006** — When an ADR is updated due to violation remediation, the system shall post a follow-up comment on the originating PR noting the status change and the updated ADR link, rather than editing the original comment.

### Notification Dispatch — Webhook Endpoint

**FR-007** — Each project connected to Agent Architect shall support configuration of exactly one webhook notification endpoint. This endpoint is the designated target for all project-level stakeholder notifications.

**FR-008** — The system shall dispatch a notification payload to the configured webhook endpoint for each of the following events: ADR published (any status), ADR status changed, Critical violation block activated, Critical violation block overridden, and violation remediated.

**FR-009** — The webhook notification payload shall include at minimum: the event type, ADR identifier, ADR status, project identifier, trigger source type, timestamp of the event, a direct link to the Confluence ADR page, and — when violations are present — the list of violations with name, domain, and severity.

**FR-010** — The webhook notification payload shall be structured and consistent across all event types, enabling the receiving system to parse and route messages without custom logic per event type.

**FR-011** — When no webhook endpoint is configured for a project, the system shall log the absence and proceed without dispatching a webhook notification. The absence of a configured endpoint shall not block ADR publication or GitLab PR comment dispatch.

### Retry Behavior

**FR-012** — When a notification delivery attempt fails (GitLab PR comment or webhook dispatch), the system shall make exactly one automated retry after a configurable delay.

**FR-013** — The retry delay shall be configurable per notification channel (GitLab comment retry delay and webhook retry delay may be configured independently).

**FR-014** — If the single retry also fails, the system shall log the final failure with the event details, channel, error classification, and timestamp, and shall not attempt further automated retries.

**FR-015** — Notification delivery failures shall be surfaced in the agent's activity log and counted in the agent's observability dashboard, but shall not alter the ADR status or block any agent operation.

### Non-Blocking Behavior

**FR-016** — Notification dispatch shall not block or delay ADR publication to Confluence. ADR publication and notification dispatch are independent operations; a failure in one shall not cause a failure in the other.

**FR-017** — The completion of notification dispatch (success or final failure) shall not be a prerequisite for the agent marking an evaluation cycle as complete.

**FR-018** — When Confluence publication of an ADR is deferred due to a Confluence outage (per FR-023 of the PRD), notification dispatch shall also be deferred until the ADR is successfully published, ensuring notifications always reference a live Confluence page.

### Configuration

**FR-019** — The webhook endpoint for each project shall be configurable by an authorized architect without requiring a system deployment.

**FR-020** — The set of event types that trigger a webhook notification shall be configurable per project, allowing a project to suppress notifications for lower-significance events (e.g., `Accepted` ADRs) while retaining notifications for violations and blocks.

**FR-021** — The configurable retry delay shall have a defined minimum and maximum bound to prevent misconfiguration that results in either immediate hammering of a failing endpoint or excessively delayed retries.

---

## User Stories

### Epic: Stakeholder Awareness & Notification

**US-N-001** *(P1)*
As **Jordan (Senior Developer)**, I want to receive a comment on my PR when the agent completes its evaluation so that I can see the ADR outcome and any violations without leaving my existing review workflow.

**US-N-002** *(P1)*
As **Sam (Engineering Manager)**, I want my team's communication channel to receive a notification when a new ADR is published for my project so that I maintain awareness of architectural decisions as they are recorded, without monitoring Confluence manually.

**US-N-003** *(P1)*
As **Alex (Enterprise Architect)**, I want to be notified immediately when a Critical violation blocks an ADR so that I can review it promptly and prevent delivery stalls.

**US-N-004** *(P2)*
As **Jordan (Senior Developer)**, I want the PR comment to clearly list which practices were violated and at what severity so that I understand exactly what I need to remediate without reading the full ADR first.

**US-N-005** *(P2)*
As **Sam (Engineering Manager)**, I want to receive a notification when a violation that was flagged on my project is remediated so that I can close the loop on tracked architectural debt without polling the violation register.

**US-N-006** *(P2)*
As **Alex (Enterprise Architect)**, I want to receive a notification when I override a Critical violation block so that the override event is confirmed in my communication channel and I have a record independent of Confluence.

**US-N-007** *(P2)*
As **Morgan (DevOps Engineer)**, I want notification failures to be logged and surfaced in the agent's dashboard rather than silently dropped so that I can identify and repair misconfigured webhook endpoints before they cause a notification blind spot.

**US-N-008** *(P3)*
As **Sam (Engineering Manager)**, I want to configure which notification events are dispatched to my team's webhook endpoint so that my team is not flooded with low-significance notifications and high-importance events remain visible.

**US-N-009** *(P3)*
As **Alex (Enterprise Architect)**, I want PR comments generated by the agent to be visually distinct from human reviewer comments so that developers can immediately identify agent-generated feedback without confusion.

---

## User Scenarios & Acceptance Criteria

### Scenario N-1: ADR Published with No Violations — PR Triggered

**Story Reference:** US-N-001

> **Given** a high-impact PR was the trigger source for an evaluation that produced a compliant ADR with status `Accepted`
> **When** the ADR is successfully published to Confluence
> **Then** the agent posts a comment on the originating GitLab PR containing the ADR identifier, status `Accepted`, and a direct link to the Confluence ADR page; and a webhook notification is dispatched to the project's configured endpoint with the full event payload.

**Verification:**
- A comment labeled `[Agent Architect — Review]` appears on the PR within the configured notification window after Confluence publication
- The comment contains the ADR identifier, the status `Accepted`, and a valid Confluence URL
- The webhook payload contains all required fields (event type, ADR ID, status, project ID, trigger source, timestamp, Confluence link)
- The comment does not contain a violation list (no violations were detected)
- No notification is sent before the Confluence ADR page exists

---

### Scenario N-2: ADR Published with Major Violations — PR Triggered

**Story Reference:** US-N-001, US-N-004

> **Given** a high-impact PR triggered an evaluation that produced an ADR with status `Accepted with Violations` containing two Major violations
> **When** the ADR is published to Confluence
> **Then** the PR comment lists both violations by name, domain, and severity, alongside the ADR identifier, status, and Confluence link; and the webhook payload includes the full violation list.

**Verification:**
- PR comment contains `Accepted with Violations` status
- PR comment lists each violation's name, domain, and severity level
- Webhook payload includes the violations array with all required fields per violation
- Comment is labeled `[Agent Architect — Review]`
- No publication blocking occurs (Major violations do not block publication)

---

### Scenario N-3: Critical Violation Blocks ADR — Notification Before Publication

**Story Reference:** US-N-003

> **Given** an evaluation produces an ADR with status `Blocked` due to a Critical violation
> **When** the agent determines the ADR cannot be published
> **Then** a webhook notification is dispatched to the project endpoint with event type `CRITICAL_VIOLATION_BLOCKED`, and a comment is posted on the originating PR (if PR-triggered) with the `[Agent Architect — Review]` label stating the block and requiring architect review — without a Confluence link, since no ADR page exists yet.

**Verification:**
- Webhook notification is dispatched with event type `CRITICAL_VIOLATION_BLOCKED`
- PR comment (if applicable) states the block explicitly and does not include a dead Confluence link
- No Confluence ADR page is created at this stage
- Alex and Sam are reached via the configured notification channel

---

### Scenario N-4: Notification Delivery Failure with Retry

**Story Reference:** US-N-007

> **Given** an ADR has been published and notification dispatch is initiated
> **When** the first webhook delivery attempt fails (e.g., endpoint returns an error)
> **Then** the system waits for the configured retry delay and makes exactly one retry attempt; if the retry succeeds, the notification is delivered and logged as `SUCCESS_AFTER_RETRY`; if the retry also fails, the failure is logged with full context and no further retry is attempted.

**Verification:**
- Exactly one retry is attempted, no more
- The retry occurs after the configured delay (not immediately)
- Both the initial failure and the retry outcome are logged with timestamps and error classification
- A failed notification does not alter the ADR status or block any subsequent agent operations
- The failure is visible in the agent's activity dashboard
- No notification is silently dropped without a log entry

---

### Scenario N-5: Violation Remediated — Follow-Up Comment and Webhook

**Story Reference:** US-N-005

> **Given** a PR previously received an `[Agent Architect — Review]` comment noting `Accepted with Violations`
> **When** the developer revises the PR and the re-evaluation produces a compliant result with status `Accepted`
> **Then** the agent posts a new comment on the PR noting the status change to `Accepted` with the updated Confluence ADR link, and dispatches a webhook notification with event type `VIOLATION_REMEDIATED`.

**Verification:**
- A second comment is added to the PR (the original comment is not edited)
- The new comment references the updated ADR status and includes the Confluence link
- Webhook payload event type is `VIOLATION_REMEDIATED`
- The original `Accepted with Violations` comment remains visible in the PR history for audit purposes

---

### Scenario N-6: No Webhook Endpoint Configured

**Story Reference:** US-N-007

> **Given** a project has no webhook endpoint configured
> **When** an ADR is published for that project
> **Then** the system posts the PR comment (if applicable), logs that no webhook endpoint is configured for the project, and proceeds without dispatching a webhook notification. No error state is raised.

**Verification:**
- The GitLab PR comment is posted normally
- The activity log contains an entry indicating `WEBHOOK_NOT_CONFIGURED` for the project
- No error is raised; no agent operation is blocked
- The ADR is published to Confluence regardless

---

### Scenario N-7: Non-PR Trigger — Webhook Only

**Story Reference:** US-N-001 (edge case), US-N-002

> **Given** an ADR was triggered by an SDD spec creation (not a GitLab PR)
> **When** the ADR is published
> **Then** the system dispatches a webhook notification to the project's configured endpoint and does not attempt to post a GitLab PR comment.

**Verification:**
- No GitLab PR comment is created
- Webhook notification is dispatched with the correct event type and ADR details
- The activity log correctly records the trigger source as `SDD_SPEC` and the notification channel used as `WEBHOOK_ONLY`

---

### Scenario N-8: Deferred Notification Due to Confluence Outage

**Story Reference:** US-N-001 (dependency on FR-018)

> **Given** an ADR is generated but Confluence publication is deferred due to a Confluence outage
> **When** Confluence publication eventually succeeds after retry
> **Then** notifications are dispatched only after successful publication, containing the live Confluence URL.

**Verification:**
- No notification is sent while the Confluence page does not exist
- Notification is sent within the configured window after Confluence publication succeeds
- The Confluence link in the notification resolves to a live page

---

## Success Criteria

### Delivery Reliability

| Metric | Target |
|---|---|
| Percentage of ADR publication events that result in a successful notification (PR comment and/or webhook) within 15 minutes of ADR publication | ≥ 95% |
| Percentage of Critical violation block events that result in a notification reaching the architect within the configured alert window | 100% |
| Notification failures that are silently dropped (no log entry, no retry attempted) | 0 |

### Correctness

| Metric | Target |
|---|---|
| PR comments that contain all required fields (ADR ID, status, Confluence link) for their event type | 100% |
| Webhook payloads that contain all required fields for their event type | 100% |
| Agent-authored PR comments that are misidentified as human reviewer comments (missing `[Agent Architect — Review]` label) | 0 |
| Notifications dispatched before the ADR Confluence page exists (excluding Critical block event, which is pre-publication by design) | 0 |

### Configuration & Operational Health

| Metric | Target |
|---|---|
| Time for an authorized architect to update a project's webhook endpoint and have it take effect for the next event | ≤ 5 minutes |
| Notification delivery failures visible in the agent dashboard within 5 minutes of the failure | 100% |
| Mean time to detect a misconfigured webhook endpoint (from first failure to dashboard visibility) | ≤ 5 minutes |

### Developer Experience

| Metric | Target |
|---|---|
| Developer survey: "I was aware of my ADR outcome without leaving my PR review workflow" | ≥ 80% agreement |
| Reduction in time between ADR publication and developer acknowledgment of violation (vs. passive Confluence discovery baseline) | Measurable reduction within first 30 days |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-N-01 | Each project has at most one webhook endpoint; multi-endpoint fan-out per project is a future capability | Teams requiring delivery to multiple channels must use an intermediary (e.g., a router webhook) in v1 |
| A-N-02 | The receiving webhook endpoint accepts a standard HTTPS POST with a JSON body; authentication to the endpoint (if required) is handled via a secret token included in the payload header, configurable per project | Endpoints requiring OAuth or custom auth schemes would need additional configuration options |
| A-N-03 | The configurable retry delay has a sensible default (e.g., 60 seconds) that applies unless overridden; the feature ships with a documented default | Projects that do not configure a retry delay receive predictable behavior without additional setup |
| A-N-04 | ADR publication is considered "complete" (and notifications are triggered) upon receiving a successful confirmation from Confluence, not upon initiating the write | If Confluence returns a success response before the page is fully indexed, notification links may momentarily resolve slowly but will not be dead |
| A-N-05 | The PR comment notification and webhook notification are dispatched as independent operations; failure of one does not prevent the other from being attempted | If coupling is required (e.g., both must succeed or both must fail), retry logic becomes significantly more complex |
| A-N-06 | Per PRD Assumption A-09, an existing team communication platform is already connected to the webhook endpoint (e.g., Slack incoming webhook, Teams connector); Agent Architect does not configure or provision that receiving integration | If no receiving integration exists, webhook notifications are dispatched but not surfaced to users |
| A-N-07 | GitLab PR comments are accessible to all project members with at least Reporter access in GitLab, matching the existing PR review audience | If projects use restrictive GitLab access policies, comment visibility may be limited |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Email notifications** — This feature delivers to GitLab PR comments and webhook endpoints only. Email delivery is not in scope.
2. **Per-user notification preferences** — Notification targeting is per-project, not per-individual user. Routing to specific users within a channel is the responsibility of the receiving webhook integration.
3. **Multi-endpoint fan-out** — Each project supports one webhook endpoint. Delivering to multiple endpoints simultaneously is a future capability.
4. **Notification deduplication across channels** — If a stakeholder receives both a GitLab PR comment notification and a channel notification (via webhook), the feature does not suppress one in favor of the other. Both are dispatched independently.
5. **Rich notification formatting** — Notification content is structured and complete, but visual formatting (e.g., emoji, color-coded severity indicators, interactive buttons) is governed by the receiving platform, not this feature.
6. **Read receipts or delivery acknowledgment** — The feature logs delivery success or failure at the transport level; it does not confirm that a human has read the notification.
7. **Notification scheduling or batching** — Each event triggers its own notification immediately; digest-style batched notifications (e.g., "daily summary of ADRs") are not in scope.
8. **Notification history UI** — Notification history is available in the agent activity log; a dedicated notification history interface is not in scope.
9. **Webhook endpoint health monitoring** — The feature retries on failure but does not proactively test or monitor the health of configured endpoints between events.
10. **Notifications for routine (non-evaluated) events** — Per FR-004 of the PRD, routine events are logged but not evaluated. The notifier does not dispatch notifications for events classified as routine.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-N-001 | For Critical violation blocks, should the PR comment and webhook notification be dispatched at the moment of block detection (before any Confluence ADR page exists) or deferred until the ADR is published with `Blocked` status? The feature currently specifies immediate dispatch for Critical blocks (Scenario N-3), which means the notification precedes the Confluence page. If architects prefer all notifications to reference a live Confluence page, the Critical block notification must be split: an immediate alert notification and a separate ADR-link notification upon publication. **[NEEDS CLARIFICATION]** | Determines whether Critical block notifications are event-driven (immediate, no Confluence link) or page-driven (deferred, with link); affects architect response time | Enterprise Architect + Product Owner |
| OQ-N-002 | Should the single retry on failure be applied independently per channel (i.e., a failed webhook gets one retry and a failed PR comment gets one retry, independently) or is the retry budget shared across both channels for a given event (i.e., one combined retry attempt covers both)? The feature currently assumes independent retry per channel. **[NEEDS CLARIFICATION]** | Determines retry budget design; shared retry budget reduces noise but may leave one channel unnotified if the other succeeds | Engineering Manager + DevOps Engineer |

---

*Feature specification prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented and subject to revision upon stakeholder review. Open questions must be resolved before transitioning to technical design.*