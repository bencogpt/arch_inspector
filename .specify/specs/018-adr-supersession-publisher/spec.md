# Feature Specification: ADR Supersession Publisher

**Feature ID:** FEAT-ARCH-005
**Document Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`
**Parent PRD:** PRD-AGENT-ARCH-001
**Constitution Version:** 1.0.0

---

## Overview

### Context and Problem Being Solved

Architecture Decision Records exist to create a permanent, auditable record of decisions made at a point in time. When a decision changes — whether due to technology evolution, standards updates, compliance requirements, or deliberate architectural revision — the original record must remain intact while the new decision must be formally documented and linked to what it replaces.

Current agent behavior (per Constitution Principle 6) prohibits modifying published ADR pages in Confluence. This creates a gap: when a superseding decision is made, there is no automated mechanism to formally connect the new ADR to its predecessor, notify stakeholders that the original decision is no longer current, and maintain navigable continuity across the full decision lineage.

Without this feature, engineers and auditors face three failure modes:

1. **Silent supersession** — A new ADR is published with no reference to the one it replaces; the original remains visible as apparently-active guidance.
2. **Manual annotation** — An architect manually edits the original Confluence page, violating the create-only constraint and breaking the immutability guarantee.
3. **Orphaned history** — The relationship between decisions exists only in a developer's head, invisible to audit trails, new team members, and compliance reviewers.

### Why This Feature Matters Now

Three conditions make this feature urgent relative to the current agent roadmap:

1. **ADR volume is growing.** As Agent Architect begins generating ADRs automatically at scale, the rate of supersession events will grow proportionally. An unhandled supersession at volume produces compounding confusion — not an isolated documentation gap.
2. **Audit requirements demand lineage.** Taylor (Technical Auditor) cannot satisfy audit reviewers with a Confluence space containing ADRs of unknown currency. Every ADR must have a verifiable status: active, superseded, or blocked.
3. **The create-only constraint already exists.** This feature enforces that constraint rather than working around it — a supersession notice as a child page is the only compliant mechanism available within the constitution's boundary rules.

---

## Functional Requirements

### Supersession Trigger

**FR-001** — The system shall recognize a supersession intent when a new high-impact evaluation produces an ADR that explicitly references one or more existing ADR identifiers as the decisions being replaced.

**FR-002** — A supersession reference shall be expressible from three trigger sources: within an SDD spec artifact, within a GitLab PR description or label, and within a Claude Code decision artifact.

**FR-003** — The system shall validate that each referenced predecessor ADR identifier exists in the Confluence ADR space before proceeding with the supersession workflow; an unresolvable reference shall halt the workflow and notify the initiating actor.

**FR-004** — A single new ADR shall be permitted to supersede multiple predecessor ADRs simultaneously; each predecessor shall receive its own supersession notice.

### Superseding ADR Creation

**FR-005** — The system shall create the superseding ADR as a new Confluence page using the standard enterprise ADR template, identical in structure to any other agent-generated ADR.

**FR-006** — The superseding ADR shall contain a `Supersedes` field in its metadata section that lists every predecessor ADR by identifier and title, with a navigable link to each predecessor's Confluence page.

**FR-007** — The superseding ADR shall contain a `Supersession Rationale` section that explains why the predecessor decision is being replaced, derived from the triggering artifact's content without requiring additional manual input.

**FR-008** — The superseding ADR shall carry the standard ADR status workflow: `Accepted`, `Accepted with Violations`, or `Blocked`, evaluated independently of the predecessor's status.

**FR-009** — The superseding ADR shall include the `skills-library-version` at the time of its evaluation, independent of the version recorded in the predecessor ADR.

**FR-010** — The superseding ADR identifier shall follow the same sequential assignment scheme as all other agent-generated ADRs; it shall not inherit or modify the predecessor's identifier.

### Supersession Notice on Predecessor ADR

**FR-011** — The system shall append a supersession notice to each predecessor ADR by creating a new Confluence child page under the predecessor ADR's page — the original ADR page body shall not be modified under any circumstances.

**FR-012** — The supersession notice child page shall contain the following information: the superseding ADR identifier and title, a navigable link to the superseding ADR page, the timestamp of the supersession event, the identity of the actor or trigger source that initiated the supersession, and a plain-language statement that the parent ADR is no longer the active decision record.

**FR-013** — The supersession notice child page shall carry a standardized title format that makes its purpose immediately identifiable when browsing the Confluence page tree (e.g., indicating it is a supersession notice for a specific ADR).

**FR-014** — The original ADR page shall remain fully intact and unmodified; its body content, status, metadata, and page history shall be preserved exactly as published.

**FR-015** — If the predecessor ADR already has one or more existing supersession notices (i.e., it has been referenced in a supersession chain before), the system shall create an additional child page for the new supersession notice rather than modifying any existing child page.

### Supersession Chain Integrity

**FR-016** — The system shall detect and record circular supersession references (ADR-A supersedes ADR-B which supersedes ADR-A) and reject the supersession workflow with a notification to the initiating actor, rather than creating a circular reference in Confluence.

**FR-017** — The system shall detect and warn — but not block — when a superseding ADR itself has already been superseded, as this indicates a multi-generation supersession chain that may require architect review.

**FR-018** — The system shall maintain a supersession lineage record in the violation and activity register, enabling the full chain of decisions from earliest to most current to be reconstructed for any given architectural topic.

### Notification and Visibility

**FR-019** — Upon successful completion of a supersession event, the system shall notify all stakeholders who were designated on the predecessor ADR at the time of its original publication.

**FR-020** — The notification shall identify: which ADR has been superseded, which new ADR replaces it, the supersession rationale summary, and where to find both records in Confluence.

**FR-021** — If the predecessor ADR carries a status of `Blocked` (never fully accepted), the supersession workflow shall proceed but the notification shall include an explicit note that the superseded ADR was never accepted.

**FR-022** — If the predecessor ADR contains unresolved violations with status `Open`, the system shall include a warning in the notification that open violations from the predecessor may carry forward as architectural context and require explicit acknowledgment in the superseding ADR.

### Publication Failure Handling

**FR-023** — If creation of the superseding ADR page fails, the system shall not proceed to create the supersession notice child page on the predecessor; the supersession event shall be queued as a whole and retried.

**FR-024** — If creation of the superseding ADR succeeds but creation of the supersession notice child page fails, the system shall alert designated architects that partial supersession has occurred — the new ADR exists but the predecessor has not been annotated — and retry the child page creation independently.

**FR-025** — All supersession workflow stages (ADR creation, child page creation, notification delivery) shall be logged individually with timestamps and outcomes, enabling partial failure diagnosis.

---

## User Stories

### Primary Flow: Initiating a Supersession

**US-SUP-001** *(P1)*
As **Jordan (Senior Developer)**, I want to declare in my spec or PR that my new architectural decision replaces a specific existing ADR so that the Agent automatically creates the new ADR with the correct lineage and annotates the old one, without me needing to manually update anything in Confluence.

**US-SUP-002** *(P1)*
As **Taylor (Technical Auditor)**, I want every superseded ADR to have a visible, navigable notice showing which decision replaced it and when, so that I can determine the current active decision for any architectural topic during an audit without ambiguity or manual research.

**US-SUP-003** *(P1)*
As **Alex (Enterprise Architect)**, I want the original ADR page body to remain completely unmodified after a supersession so that the immutability guarantee of the ADR record is preserved and the audit trail is unbroken.

### Visibility and Navigation

**US-SUP-004** *(P2)*
As **Sam (Engineering Manager)**, I want to receive a notification when one of my team's ADRs is superseded so that I am aware of architectural direction changes without having to monitor Confluence manually.

**US-SUP-005** *(P2)*
As **Taylor (Technical Auditor)**, I want to navigate from a superseded ADR directly to the ADR that replaced it (and vice versa) so that I can trace the full decision history for any architectural area without searching Confluence by keyword.

**US-SUP-006** *(P2)*
As **Alex (Enterprise Architect)**, I want a warning when a new ADR supersedes a predecessor that still carries open violations so that I can make an explicit decision about whether those violations are resolved, inherited, or irrelevant to the new decision.

### Error and Edge Cases

**US-SUP-007** *(P2)*
As **Jordan (Senior Developer)**, I want to be notified immediately if the ADR identifier I referenced as a predecessor does not exist in Confluence so that I can correct the reference before the supersession workflow proceeds incorrectly.

**US-SUP-008** *(P3)*
As **Alex (Enterprise Architect)**, I want the system to warn me — without blocking — when I am creating a supersession chain that spans more than two generations so that I can review whether the decision lineage is becoming too complex to be navigable.

**US-SUP-009** *(P3)*
As **Taylor (Technical Auditor)**, I want the full supersession chain (from earliest decision to most current) to be reconstructable from the agent's activity register so that I can produce a complete decision lineage report for a given architectural domain without depending solely on Confluence navigation.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Standard Single-Predecessor Supersession

**Story Reference:** US-SUP-001, US-SUP-002, US-SUP-003

> **Given** Jordan submits a spec that declares a new DBMS selection and references ADR-042 as the predecessor decision being replaced
> **When** the agent classifies the trigger as high-impact and completes its evaluation
> **Then** the agent creates a new superseding ADR (e.g., ADR-087) in Confluence with a `Supersedes: ADR-042` field and a `Supersession Rationale` section; the agent creates a child page under ADR-042 containing the supersession notice with a link to ADR-087; the body of ADR-042 is unchanged; and stakeholders designated on ADR-042 are notified.

**Verification:**
- ADR-087 exists as a new Confluence page and contains `Supersedes: ADR-042` with a functional link
- ADR-087 contains a `Supersession Rationale` section populated from the spec content
- ADR-042 body content is byte-for-byte identical to its pre-supersession state
- A child page exists under ADR-042 containing: ADR-087 identifier and title, link to ADR-087, supersession timestamp, initiating actor identity, and plain-language supersession statement
- Stakeholders originally notified about ADR-042 receive a supersession notification
- The supersession event appears in the agent activity log

---

### Scenario 2: Multi-Predecessor Supersession

**Story Reference:** US-SUP-001, US-SUP-002

> **Given** a new spec supersedes two existing ADRs simultaneously (ADR-031 covering API design and ADR-044 covering service boundary definition, both replaced by a new unified service contract decision)
> **When** the agent processes the trigger
> **Then** a single new superseding ADR is created referencing both predecessors; a separate supersession notice child page is created under each of ADR-031 and ADR-044; neither original page body is modified; and stakeholders for both predecessor ADRs are notified.

**Verification:**
- One new ADR exists referencing both ADR-031 and ADR-044 in its `Supersedes` field
- ADR-031 has exactly one new child page with the supersession notice
- ADR-044 has exactly one new child page with the supersession notice
- Both original page bodies are unmodified
- Notifications are sent to stakeholders of both ADR-031 and ADR-044 (distinct recipient lists may overlap; deduplication is acceptable)

---

### Scenario 3: Unresolvable Predecessor Reference

**Story Reference:** US-SUP-007

> **Given** Jordan submits a spec referencing ADR-999 as the predecessor, but no ADR with that identifier exists in the Confluence space
> **When** the agent attempts to validate the predecessor reference
> **Then** the supersession workflow halts before any Confluence pages are created, Jordan receives an immediate notification identifying the unresolvable reference, and the event is logged with classification "Supersession Halted — Invalid Reference."

**Verification:**
- No new Confluence pages are created (no superseding ADR, no notice child pages)
- Jordan receives a notification within the configured alert window identifying ADR-999 as unresolvable
- The agent activity log records the halt with the invalid identifier and timestamp
- The workflow can be re-initiated once Jordan corrects the reference

---

### Scenario 4: Predecessor Has Open Violations

**Story Reference:** US-SUP-006

> **Given** ADR-055 has status "Accepted with Violations" and its violation register entry is "Open"
> **When** a new spec triggers a supersession of ADR-055
> **Then** the supersession workflow proceeds and completes normally; the notification to stakeholders includes an explicit warning that ADR-055 carried open violations at the time of supersession; the superseding ADR's `Supersession Rationale` section includes a note that open violations existed on the predecessor.

**Verification:**
- Supersession completes; new ADR and child notice page are both created
- Stakeholder notification contains language identifying the open violation status of the predecessor
- Superseding ADR's `Supersession Rationale` references the predecessor's open violation status
- The violation register entry for ADR-055's violation is not automatically closed; it retains its open status pending explicit architect review

---

### Scenario 5: Circular Supersession Reference Rejected

**Story Reference:** US-SUP-016 (FR-016)

> **Given** a spec is submitted that would cause ADR-A to supersede ADR-B, but ADR-B already supersedes ADR-A (either directly or through a chain)
> **When** the agent performs supersession chain validation
> **Then** the workflow is rejected before any Confluence pages are created, the initiating actor receives a notification identifying the circular reference, and the event is logged with classification "Supersession Rejected — Circular Reference."

**Verification:**
- No Confluence pages created
- Initiating actor notified with a description of the detected cycle
- Agent activity log records the rejection with full chain detail
- No partial state exists in Confluence

---

### Scenario 6: Partial Publication Failure — Superseding ADR Created, Notice Fails

**Story Reference:** US-SUP-024 (FR-024)

> **Given** the superseding ADR page is successfully created in Confluence but the subsequent creation of the supersession notice child page on the predecessor fails due to a transient Confluence error
> **When** the failure is detected
> **Then** designated architects are alerted that partial supersession has occurred; the child page creation is queued for independent retry; and the supersession event status in the activity log is "Partial — Notice Pending" until the child page is successfully created.

**Verification:**
- Architect alert is delivered within the configured notification window
- Child page creation is retried without re-creating the already-successful superseding ADR (idempotency)
- Activity log transitions from "Partial — Notice Pending" to "Complete" once the child page is created
- The superseding ADR itself is not rolled back or modified during the retry period

---

### Scenario 7: Superseded ADR Was Never Accepted (Blocked Status)

**Story Reference:** US-SUP-021 (FR-021)

> **Given** ADR-067 has status "Blocked" (a critical violation was never resolved or overridden)
> **When** a new spec supersedes ADR-067
> **Then** the supersession workflow proceeds normally; the stakeholder notification explicitly states that the superseded ADR was never accepted; and the supersession notice child page includes the predecessor's "Blocked" status.

**Verification:**
- Supersession completes and produces both the new ADR and the child notice page
- Child notice page displays ADR-067's status as "Blocked" rather than implying it was an active accepted decision
- Notification includes explicit language noting the predecessor was never accepted

---

## Success Criteria

### Completeness and Integrity

| Criterion | Target |
|---|---|
| Percentage of supersession events where the original ADR page body remains byte-for-byte unmodified | 100% |
| Percentage of supersession events where both the superseding ADR and the predecessor notice child page are successfully created | ≥ 98% within the retry window |
| Percentage of superseding ADRs that contain a populated `Supersedes` field with valid links to all predecessors | 100% |
| Percentage of predecessor ADRs that receive a supersession notice child page within the configured SLA | ≥ 98% |

### Auditability and Lineage

| Criterion | Target |
|---|---|
| Time for Taylor (Auditor) to navigate from a superseded ADR to its current replacement using only Confluence navigation | ≤ 30 seconds |
| Percentage of supersession events where the full lineage chain is reconstructable from the agent activity register alone | 100% |
| Percentage of superseded ADRs that a new team member could identify as "no longer current" from the Confluence page alone (without needing to consult the register) | ≥ 95% (qualitative audit test) |

### Error Detection and Communication

| Criterion | Target |
|---|---|
| Percentage of circular reference attempts that are caught and rejected before any Confluence pages are created | 100% |
| Percentage of invalid predecessor reference attempts that trigger an initiating-actor notification within the configured alert window | 100% |
| Percentage of partial publication failures that trigger an architect alert within the configured notification window | 100% |

### Developer and Architect Experience

| Criterion | Target |
|---|---|
| Manual Confluence actions required by Jordan to complete a supersession after declaring the predecessor in a spec or PR | 0 |
| Reduction in Confluence page history edits on ADR pages after feature activation (baseline: any edits to published ADRs) | 100% elimination of ADR body edits |
| Developer satisfaction score for supersession workflow clarity | ≥ 4/5 |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-SUP-01 | ADR identifiers follow a consistent, parseable sequential format (e.g., "ADR-NNN") across all projects; the agent can resolve an identifier to a Confluence page URL deterministically | Without a consistent identifier scheme, predecessor lookups require fuzzy search, introducing resolution errors |
| A-SUP-02 | The enterprise ADR template already includes a `Supersedes` metadata field (or has an unambiguous location where such a field can be added); this feature does not require a template redesign | If the template must be modified, template versioning and backward compatibility with existing ADRs must be addressed, extending scope |
| A-SUP-03 | Confluence supports child page creation on any existing page within the ADR space without additional permission grants beyond the agent's existing service account | If child page creation requires separate permissions, a Confluence admin action is required before deployment |
| A-SUP-04 | Stakeholder notification lists are stored on the original ADR record at publication time and are retrievable by the agent at supersession time without requiring a manual lookup | If stakeholder lists are not persisted, notification delivery at supersession time becomes unreliable |
| A-SUP-05 | The agent activity register is the authoritative source for supersession chain reconstruction; Confluence page structure is the human-navigable interface, not the system of record for lineage | If Confluence becomes the system of record, page hierarchy and linking become critical infrastructure rather than a display layer |
| A-SUP-06 | A supersession is always initiated by a new high-impact decision artifact; architects cannot trigger a supersession administratively (e.g., to retire an obsolete ADR without a replacement) — this is considered out of scope for v1 | Without an administrative retirement path, obsolete ADRs with no technical replacement accumulate as apparently-active decisions |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Administrative ADR retirement without a replacement** — Marking an ADR as obsolete or retired without a superseding decision is not handled by this feature. A supersession requires a new decision; sunset-only workflows are a future capability.

2. **Modification of the original ADR page body under any circumstances** — This is a hard constitutional constraint, not a design choice. Any mechanism that edits the original page violates Constitution Principle 6 and the create-only constraint.

3. **Retroactive supersession of pre-agent ADRs** — Applying the supersession workflow to ADRs that were manually created before Agent Architect was activated is out of scope for v1, consistent with PRD Out of Scope item 10 (no historical backfill).

4. **Bulk supersession management UI** — No interface for an architect to supersede multiple ADRs in a batch operation outside of a triggering artifact (spec, PR, or Claude Code decision).

5. **Supersession of non-ADR Confluence content** — The supersession workflow applies exclusively to agent-generated ADR pages; it does not apply to other Confluence documentation types.

6. **Automated violation inheritance** — When an open violation on a predecessor ADR has potential relevance to the superseding decision, the system warns but does not automatically create a new violation record on the superseding ADR. Violation assessment for the new ADR is performed independently through the standard evaluation workflow.

7. **Cross-project supersession** — A superseding ADR in Project A superseding a predecessor ADR in Project B is not supported in v1, consistent with the single enterprise practices library assumption (A-08 in the PRD) and single-project-space Confluence organization.

8. **Diff or comparison view between superseding and predecessor ADRs** — The supersession notice links to both records; generating an automated comparison or change summary between the two decisions is a future capability.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-SUP-001 | **How is supersession intent expressed in the triggering artifact?** Specifically: must the author explicitly declare `supersedes: ADR-NNN` using a structured field, or can the agent infer supersession intent from natural language in a spec or PR description? A structured field is deterministic and testable; inference is flexible but introduces false-positive supersession risk. **[NEEDS CLARIFICATION]** | Determines whether trigger parsing requires a schema change to the SDD spec format and whether the agent's confidence threshold for inferred supersession needs definition | Enterprise Architect + Senior Developer |
| OQ-SUP-002 | **What is the configured SLA for supersession completion (both ADR creation and notice child page creation)?** The PRD specifies a 90-second ADR generation target for standard decisions; supersession involves additional Confluence operations (child page creation on the predecessor). Should the supersession workflow share this SLA or carry a distinct, longer target? **[NEEDS CLARIFICATION]** | Determines whether supersession can be handled synchronously within the same pipeline stage as standard ADR generation or requires a separate, lower-priority queue | Engineering Manager + Enterprise Architect |
| OQ-SUP-003 | **Who is authorized to declare a supersession?** Can any developer declare a supersession in a spec or PR, or must supersession intent be approved by an architect before the workflow executes? An open model enables developer velocity; a gated model prevents accidental or unauthorized supersession of major decisions. **[NEEDS CLARIFICATION]** | If architect approval is required, a pre-supersession approval gate must be designed as part of this feature; if open, supersession revocation capability (currently out of scope) becomes a higher priority for v2 | Enterprise Architect |

---

*Feature specification prepared following Spec Kit `speckit.specify` methodology. Constitution constraints (Principle 6: create-only ADR policy; Principle 4: agent as recorder not approver; Principle 7: full observability) are encoded throughout. All assumptions subject to revision upon stakeholder review. Open questions must be resolved before technical design begins.*