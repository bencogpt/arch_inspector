# Feature Specification: Violation Register

**Document ID:** SPEC-AGENT-ARCH-004
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect detects architectural violations at the moment decisions are made and embeds them inside individual ADRs. However, violations documented only within ADRs create an invisible problem: there is no unified, queryable surface where an architect or engineering manager can see **all** violations across all projects, track their resolution lifecycle, or identify systemic patterns without manually inspecting individual Confluence pages.

The Violation Register solves the aggregation gap. It is the authoritative record of every violation Agent Architect has ever detected — organized, filterable, and lifecycle-aware — persisted in Confluence alongside the ADRs it references.

### Why This Feature Matters Now

Three conditions make the Violation Register an immediate necessity rather than a future enhancement:

1. **Violations are currently invisible at scale.** Once an ADR is published to Confluence, its violation data is locked inside a single page. An architect managing ten teams has no way to query "show me all open Critical violations in the data modeling domain this quarter" without visiting each ADR individually.

2. **The violation lifecycle has no owner without a register.** The PRD defines four violation statuses — `OPEN`, `OPEN_BLOCKED`, `RESOLVED`, `OVERRIDDEN` — but without a register, these state transitions exist only in the agent's internal logs. They are invisible to auditors (Taylor), managers (Sam), and architects (Alex) who need them for governance.

3. **Audit and compliance requirements demand a queryable violation trail.** FR-026 and FR-029 in the PRD explicitly require a violation register and query capability. The register is a contractual deliverable of the Agent Architect system, not an optional enhancement.

---

## Functional Requirements

### Register Structure & Persistence

**FR-VR-001** — The system shall maintain a Violation Register as a structured, persistent record in the designated Confluence space. The register shall be the single authoritative source of truth for all violation entries across all connected projects.

**FR-VR-002** — Every violation detected by Agent Architect shall produce exactly one entry in the Violation Register at the time of detection. An entry shall never be created without a corresponding ADR.

**FR-VR-003** — Each Violation Register entry shall contain the following fields:
- **Violation ID** — unique, sequential, system-assigned identifier
- **ADR ID** — reference to the ADR that contains the originating violation
- **Project** — the project context in which the violation was detected
- **Domain** — the practice domain of the violation (API Design, Architecture Style, Data Modeling, DBMS Selection, Search Engine Selection)
- **Practice Name** — the specific named best practice that was violated
- **Severity** — the violation severity classification (`CRITICAL`, `MAJOR`, `ADVISORY`)
- **Status** — the current lifecycle status of the violation (`OPEN`, `OPEN_BLOCKED`, `RESOLVED`, `OVERRIDDEN`)
- **Detection Timestamp** — date and time the violation was first detected
- **Trigger Source** — the type of artifact that triggered detection (SDD Spec, GitLab PR, Claude Code session)
- **Trigger Reference** — a direct link or identifier pointing to the originating artifact
- **Last Updated Timestamp** — date and time the entry was most recently modified

**FR-VR-004** — Violation Register entries shall be immutable with respect to their original detection data. Status transitions and annotations are appended to the entry; original field values are never overwritten.

**FR-VR-005** — The Violation Register shall be structured to support machine-readable query operations as well as human-readable browsing within Confluence.

### Violation Lifecycle & Status Transitions

**FR-VR-006** — Every new violation entry shall be created with status `OPEN` unless the detected violation is classified as `CRITICAL`, in which case it shall be created with status `OPEN_BLOCKED`.

**FR-VR-007** — The system shall support the following status transitions and shall enforce that no transition occurs outside of these defined paths:

| From | To | Triggering Condition |
|---|---|---|
| `OPEN` | `RESOLVED` | The originating artifact is updated to comply; re-evaluation confirms compliance |
| `OPEN` | `OVERRIDDEN` | An authorized architect submits an explicit override with documented justification |
| `OPEN_BLOCKED` | `OPEN_BLOCKED` → `OVERRIDDEN` | An authorized architect submits an override, unblocking the ADR |
| `OPEN_BLOCKED` | `RESOLVED` | The originating artifact is remediated; re-evaluation confirms compliance |
| `OVERRIDDEN` | `RESOLVED` | A previously overridden violation is subsequently remediated in the artifact |

**FR-VR-008** — When a violation transitions to `RESOLVED`, the system shall record: the resolution timestamp, the identity of the agent or user action that triggered re-evaluation, and a reference to the updated artifact version.

**FR-VR-009** — When a violation transitions to `OVERRIDDEN`, the system shall record: the identity of the authorizing architect, the override timestamp, and the full justification text provided at the time of override.

**FR-VR-010** — The Violation Register shall reflect all status transitions within the same time window used for ADR updates (consistent with the agent's configured update SLA).

**FR-VR-011** — Status transitions shall be driven exclusively by agent-detected events or authorized user override actions. No user may manually set a violation status to `RESOLVED` without a corresponding re-evaluation event confirming compliance.

### Queryability

**FR-VR-012** — Authorized users shall be able to query the Violation Register filtered by any combination of the following dimensions:
- Time range (detection timestamp, last updated timestamp)
- Domain
- Severity
- Project
- Status
- Trigger source type

**FR-VR-013** — Query results shall be returnable in a ranked or sorted view, with default sort order by detection timestamp descending (most recent first).

**FR-VR-014** — The register shall support a summary view that shows: total violation count, breakdown by severity, breakdown by domain, and breakdown by status — for any applied filter combination.

**FR-VR-015** — An authorized user shall be able to retrieve the complete entry for any violation by its Violation ID within 2 minutes of initiating a lookup, regardless of register size.

**FR-VR-016** — The register shall support a "violations by project" view that groups all violations associated with a given project, enabling project-scoped compliance assessment.

### Register–ADR Linkage

**FR-VR-017** — Every Violation Register entry shall contain a navigable link to its associated ADR in Confluence, and every ADR containing a violation shall contain a navigable link back to the corresponding Violation Register entry.

**FR-VR-018** — When an ADR status changes (e.g., from `ACCEPTED_WITH_VIOLATIONS` to `ACCEPTED`), the system shall automatically synchronize the status of all associated Violation Register entries.

**FR-VR-019** — When an ADR is superseded by a new ADR, the associated Violation Register entries shall be updated to reference the superseding ADR and retain a reference to the original.

### Access Control

**FR-VR-020** — Read access to the Violation Register shall be available to all users with read access to the Confluence space, without additional permission requirements.

**FR-VR-021** — Write access to the Violation Register (status transitions, override recording) shall be restricted to the agent's service account and, for override actions, to users in the authorized architect role. No other users may modify register entries.

**FR-VR-022** — All write operations to the Violation Register shall be logged with the identity of the actor (agent service account or named user), the timestamp, and the specific field values changed.

### Notifications

**FR-VR-023** — When a Violation Register entry status changes, the system shall notify the designated stakeholders for the associated project via the configured notification channel. The notification shall include: Violation ID, ADR ID, previous status, new status, and a direct link to the Violation Register entry.

**FR-VR-024** — The system shall generate a periodic architectural health summary that draws from the Violation Register. This summary shall include: total open violations by severity, violation trend over the reporting period, domains with the highest violation rates, and a list of all unresolved `CRITICAL` violations with their age. Reporting frequency shall be configurable per project.

---

## User Stories

### Epic: Violation Register — Visibility & Querying

**US-VR-001** *(P1)*
As **Alex (Enterprise Architect)**, I want a single location in Confluence where every detected violation across all projects is listed so that I can assess enterprise-wide architectural compliance without opening individual ADRs.

**US-VR-002** *(P1)*
As **Sam (Engineering Manager)**, I want to filter the Violation Register by project so that I can see only the violations relevant to my teams and make informed decisions about remediation priority.

**US-VR-003** *(P1)*
As **Taylor (Technical Auditor)**, I want to filter the Violation Register by time range and severity so that I can produce a complete violation record for any audit period without manual aggregation.

**US-VR-004** *(P2)*
As **Alex (Enterprise Architect)**, I want the Violation Register to show a summary breakdown of violations by domain and severity so that I can identify which practice areas are generating the most debt.

**US-VR-005** *(P2)*
As **Sam (Engineering Manager)**, I want to see the current status of every violation associated with my project so that I know which issues are still open, which are blocked, and which have been resolved.

### Epic: Violation Register — Lifecycle Management

**US-VR-006** *(P1)*
As **Agent Architect (System)**, I want every newly detected violation to automatically create a register entry so that the register is always complete without requiring manual data entry.

**US-VR-007** *(P1)*
As **Alex (Enterprise Architect)**, I want the Violation Register to automatically update a violation's status to `RESOLVED` when the originating artifact is brought into compliance so that the register reflects current reality, not stale state.

**US-VR-008** *(P1)*
As **Alex (Enterprise Architect)**, I want override actions I take on `CRITICAL` violations to be permanently recorded in the Violation Register — including my identity, the timestamp, and my justification — so that exceptions are fully traceable.

**US-VR-009** *(P2)*
As **Taylor (Technical Auditor)**, I want the Violation Register to preserve the full history of status changes for each entry — including who changed what and when — so that the audit trail is complete and tamper-evident.

**US-VR-010** *(P2)*
As **Jordan (Senior Developer)**, I want to navigate directly from a Violation Register entry to the ADR that contains the full violation context so that I understand exactly what I need to fix.

### Epic: Violation Register — Reporting

**US-VR-011** *(P2)*
As **Sam (Engineering Manager)**, I want a periodic architectural health report drawn from the Violation Register so that I can identify systemic compliance patterns before they become delivery risks.

**US-VR-012** *(P3)*
As **Riley (Product Owner)**, I want to see which active projects have open `CRITICAL` or `MAJOR` violations so that I can factor architectural risk into prioritization conversations.

### Epic: Violation Register — Error & Edge Cases

**US-VR-013** *(P2)*
As **Taylor (Technical Auditor)**, I want the register to remain consistent and complete even if a Confluence write failure occurs during violation recording so that no violation is silently lost from the register.

**US-VR-014** *(P3)*
As **Alex (Enterprise Architect)**, I want violations from superseded ADRs to remain in the register with a clear reference to both the original and superseding ADR so that historical compliance state is never lost.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: New Violation Automatically Creates Register Entry

**Story Reference:** US-VR-006

> **Given** Agent Architect completes a high-impact evaluation and detects a `MAJOR` violation in the Architecture Style domain for a GitLab PR in Project Alpha
> **When** the ADR is generated and published to Confluence
> **Then** a Violation Register entry is simultaneously created with status `OPEN`, containing all required fields (Violation ID, ADR ID, Project = "Alpha", Domain = "Architecture Style", Severity = "MAJOR", Detection Timestamp, Trigger Reference linking to the originating PR), and a navigable link from the ADR to the register entry is present.

**Verification:**
- Register entry exists in Confluence within the same time window as ADR publication
- All 11 required fields are populated; no field is null or empty
- Violation ID is unique and sequential
- ADR contains a link to the register entry; register entry contains a link to the ADR
- Status is `OPEN` (not `OPEN_BLOCKED`, since severity is `MAJOR`)

---

### Scenario 2: Critical Violation Creates Blocked Register Entry

**Story Reference:** US-VR-006, US-VR-008

> **Given** Agent Architect detects a `CRITICAL` violation during evaluation of a spec in Project Beta
> **When** the ADR is generated (but not yet published, per the Critical blocking rule)
> **Then** a Violation Register entry is created with status `OPEN_BLOCKED`, Alex and Sam are notified, and the entry contains the blocking status reason.

**Verification:**
- Register entry status is `OPEN_BLOCKED`, not `OPEN`
- Entry is created even though the ADR has not yet been published to Confluence
- Notification is sent to the designated architect and engineering manager within the configured alert window
- The Trigger Reference field links to the originating spec artifact

> **Given** Alex reviews the blocked violation and submits an override with justification "Accepted risk — migration to compliant DBMS scheduled for Q3; risk formally accepted by CISO"
> **When** the override is submitted
> **Then** the Violation Register entry transitions from `OPEN_BLOCKED` to `OVERRIDDEN`, the override record (Alex's identity, timestamp, full justification text) is appended to the entry, the ADR is published to Confluence with status `ACCEPTED_WITH_VIOLATIONS`, and the ADR contains the override metadata.

**Verification:**
- Register entry status is `OVERRIDDEN`
- Override metadata fields (identity, timestamp, justification) are all populated
- No override is possible without all three metadata fields present
- ADR is now present in Confluence
- Status of `OVERRIDDEN` does not imply `RESOLVED` — the violation is still open

---

### Scenario 3: Violation Resolved When Artifact Is Remediated

**Story Reference:** US-VR-007, Scenario 5 from PRD

> **Given** a Violation Register entry with status `OPEN` exists for a PR that used a non-standard API design pattern, and the developer updates the PR to use the approved pattern
> **When** Agent Architect re-evaluates the updated PR and finds it compliant
> **Then** the Violation Register entry transitions to `RESOLVED`, the resolution timestamp and updated artifact reference are appended to the entry, the associated ADR in Confluence updates to status `ACCEPTED`, and the Violation Notice section within the ADR is annotated as "Remediated."

**Verification:**
- Register entry status changes from `OPEN` to `RESOLVED`
- Resolution timestamp is recorded and accurate
- The existing Confluence register page is updated — no duplicate entry is created
- The associated ADR page is updated (not duplicated)
- Stakeholder notification confirms remediation and references both the Violation ID and ADR ID

---

### Scenario 4: Engineering Manager Queries Violations by Project

**Story Reference:** US-VR-002, US-VR-005

> **Given** the Violation Register contains entries across five projects
> **When** Sam filters the register to show only Project Gamma violations
> **Then** only violations associated with Project Gamma are returned, displayed with current status, severity, domain, and a link to each associated ADR.

**Verification:**
- Filter returns only Project Gamma entries; no entries from other projects appear
- Each result displays all required summary fields
- Each result includes a working navigable link to the corresponding ADR
- Results are sorted by detection timestamp descending by default
- The summary view shows: total count for Project Gamma, breakdown by severity, breakdown by status

---

### Scenario 5: Auditor Queries Violations by Time Range and Severity

**Story Reference:** US-VR-003

> **Given** a compliance audit covers the period from Q1 start to Q1 end
> **When** Taylor filters the Violation Register for that date range with severity = `CRITICAL`
> **Then** all `CRITICAL` violations detected during that period are returned, including those with status `RESOLVED` and `OVERRIDDEN`, with their complete lifecycle history visible.

**Verification:**
- All `CRITICAL` violations within the time range are returned — including resolved and overridden ones (no violations are hidden by status filter when not explicitly filtered by status)
- Each entry's full lifecycle history (status changes, timestamps, actors) is accessible from the entry
- The query completes and results are presented within a time that does not require Taylor to wait more than 2 minutes for retrieval of any individual entry
- Export or print-friendly view is available for audit submission [**NEEDS CLARIFICATION — OQ-VR-001**]

---

### Scenario 6: Register Remains Consistent During Confluence Outage

**Story Reference:** US-VR-013

> **Given** Agent Architect detects a violation and attempts to create a Violation Register entry
> **When** Confluence is unavailable at the time of the write attempt
> **Then** the violation entry is queued for retry (consistent with FR-023 from the PRD), the internal agent log records the pending entry with full field data, and the entry is successfully written to the Violation Register once Confluence recovers — with no data loss.

**Verification:**
- No violation is permanently lost due to a transient Confluence outage
- Retry attempts are logged with timestamps and outcomes
- The eventual register entry reflects the original detection timestamp (not the retry write timestamp)
- Stakeholder notification is sent if the delay exceeds the configured threshold

---

### Scenario 7: Violation from Superseded ADR Retained in Register

**Story Reference:** US-VR-014

> **Given** ADR-042 contains an open `MAJOR` violation and is subsequently superseded by ADR-055
> **When** the supersession is recorded
> **Then** the Violation Register entry for the violation from ADR-042 retains its original ADR reference, adds a reference to the superseding ADR-055, and its status and history remain intact and queryable.

**Verification:**
- The register entry is not deleted or archived upon ADR supersession
- Both the original ADR ID (ADR-042) and superseding ADR ID (ADR-055) are visible in the entry
- The violation's status and full history remain unchanged by the supersession event alone
- The entry remains searchable and filterable as before

---

## Success Criteria

### Completeness

| Metric | Target |
|---|---|
| Percentage of detected violations that have a corresponding Violation Register entry | 100% — zero violations are absent from the register |
| Maximum time between violation detection and register entry creation | Within the same publication window as the associated ADR |
| Percentage of register entries with all required fields populated | 100% — no entry is accepted with missing required fields |

### Lifecycle Accuracy

| Metric | Target |
|---|---|
| Percentage of status transitions that correctly reflect the agent's resolution events | ≥ 99% — near-zero missed or incorrect transitions |
| Time between a remediation re-evaluation completing and the register entry reflecting `RESOLVED` | Within the agent's configured update SLA |
| Percentage of override actions that include all three required metadata fields (identity, timestamp, justification) | 100% — incomplete overrides are rejected |

### Queryability & Usability

| Metric | Target |
|---|---|
| Time for an authorized user to retrieve all violations for a given project filtered by severity | ≤ 2 minutes from initiating the query |
| Time for an auditor to compile a complete violation record for a named quarter | ≤ 15 minutes using only the Violation Register, without opening individual ADRs |
| Percentage of ADRs containing violations that include a navigable link to the register entry | 100% |

### Audit & Governance

| Metric | Target |
|---|---|
| Unresolved `CRITICAL` violations without a recorded override or remediation | 0 — every `CRITICAL` violation has a disposition record |
| Percentage of violation register entries that pass independent audit review without requiring manual supplementation | ≥ 90% |
| Override records missing any of the three required metadata fields (identity, timestamp, justification) | 0 |

### Reliability

| Metric | Target |
|---|---|
| Violations lost due to Confluence write failures (i.e., never recovered after retry) | 0 |
| Register entries with incorrect status due to failed synchronization with the associated ADR | ≤ 0.5% |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-VR-01 | The Violation Register is hosted as a structured Confluence page (or page set) within the same Confluence space as the ADRs; no separate database is required for the register in v1 | A separate data store would require additional infrastructure provisioning and access control design outside this specification's scope |
| A-VR-02 | Confluence's built-in page update mechanism is sufficient for register entry lifecycle management; the register does not require transactional database guarantees for v1 | If concurrent write conflicts occur at high event volume, a more robust persistence layer would be needed |
| A-VR-03 | A "project" in the Violation Register corresponds directly to a GitLab project or group; the project identifier is reliably available from every trigger source at detection time | If project context is ambiguous or absent from some trigger payloads, entries may require manual project assignment |
| A-VR-04 | The five violation domains defined in the PRD (API Design, Architecture Style, Data Modeling, DBMS Selection, Search Engine Selection) are exhaustive for v1; no custom or additional domains are required at launch | New domains added to the skills library after launch must also be reflected in the register's domain field enumeration |
| A-VR-05 | "Authorized architect" role for override and write access is determined by existing Confluence group membership; no new identity or access management system is required | If role management requires a separate authorization system, an access control integration workstream would be added |
| A-VR-06 | The periodic architectural health summary report is delivered via the same notification channel used for violation alerts (per A-09 from the PRD); no separate reporting channel is provisioned | If stakeholders require the report in a different format or channel, a separate report delivery mechanism would be needed |
| A-VR-07 | Violation Register entries are appended-to, never deleted; `RESOLVED` and `OVERRIDDEN` statuses are lifecycle states, not removal actions | If data retention policies require deletion of resolved violations after a period, a formal purge mechanism must be designed separately |

---

## Out of Scope

The following are explicitly excluded from the Violation Register feature:

1. **Violation remediation tooling** — The register tracks violation status; it does not provide tools, suggestions, or automated fixes to resolve violations.
2. **Cross-organization or multi-tenant registers** — The register serves a single enterprise Confluence space. Multi-tenant or federated registers across separate Confluence instances are not supported in v1.
3. **Real-time dashboard or analytics UI** — The register provides queryable Confluence pages; it does not include a custom-built analytics dashboard, chart visualizations, or a dedicated web application.
4. **Automated ticket or issue creation from violations** — Violations are recorded in the register; automated creation of GitLab issues, Jira tickets, or other task-tracking records from register entries is not in scope.
5. **Manual violation entry** — All register entries originate from agent-detected events. Human-authored violations entered directly into the register are not supported.
6. **Backfill of pre-activation violations** — Consistent with the PRD Out of Scope item 10, the register only captures violations from the point of Agent Architect activation forward.
7. **Per-project custom severity taxonomies** — All projects share the same three-tier severity taxonomy (`CRITICAL`, `MAJOR`, `ADVISORY`). Project-specific severity overrides are a future capability.
8. **Violation trend forecasting or predictive analysis** — The register provides historical data; predictive or ML-based trend modeling is not in scope.
9. **Integration with external GRC (Governance, Risk, and Compliance) platforms** — The register serves Confluence; export to or synchronization with GRC tools such as ServiceNow, Archer, or Vanta is not in scope for v1.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-VR-001 | Does Taylor (Technical Auditor) require an export capability from the Violation Register (e.g., CSV, PDF) for submission to external audit bodies, or is a print-friendly Confluence view sufficient for audit purposes? | If external export is required, a dedicated export function must be designed; if Confluence's native print/export covers audit needs, no additional work is needed | Technical Auditor + Legal/Compliance |
| OQ-VR-002 | When a `CRITICAL` violation is overridden and later the originating project is decommissioned, should the register entry transition to `RESOLVED` automatically or remain permanently `OVERRIDDEN`? The answer affects the meaning of the `OVERRIDDEN` status at end-of-project lifecycle. | Determines whether project decommission events must be consumed as lifecycle signals by the agent | Enterprise Architect |
| OQ-VR-003 | Is the Violation Register a single consolidated Confluence page with structured content, a structured table within a parent page, or a hierarchy of child pages (one per project)? The choice affects how query filtering is implemented within Confluence's native capabilities. | Significantly impacts how "queryability" is achieved in practice within the Confluence constraint — a single-page table supports native filtering differently than a page-per-project hierarchy | Enterprise Architect + Technical Auditor |

---

*Specification prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented above and subject to revision upon stakeholder review. Open questions OQ-VR-001 through OQ-VR-003 must be resolved before transitioning this feature to technical design.*