# Feature Specification: Violation Register Query Interface

**Feature ID:** FEAT-AGENT-ARCH-004
**Status:** Draft
**Version:** 1.0
**Parent PRD:** PRD-AGENT-ARCH-001
**Methodology:** Spec Kit `speckit.specify`
**Skills Library Version Evaluated Against:** [To be set at implementation]

---

## Overview

### Context and Problem Being Solved

The Agent Architect system detects and records architectural violations across all connected projects, storing each violation alongside its corresponding ADR in Confluence. As the agent operates continuously across multiple teams and projects, the volume of violation records grows rapidly. Currently, FR-026 establishes the violation register as a queryable record, but no structured interface exists to make that data actionable.

Engineering managers and technical auditors currently have no systematic way to answer questions that directly affect delivery risk and compliance posture:

- Which open Critical violations exist across all projects right now?
- How many API Design violations has a specific team accumulated this quarter?
- Which violations flagged last sprint remain unresolved?
- Is the violation rate improving or worsening over time?

Without a query interface, violation data is stranded in individual ADR pages. Answering these questions requires manually reading dozens of Confluence pages, producing delayed and error-prone situational awareness.

### Why This Feature Matters Now

Two pressures make this feature urgent at this stage of the Agent Architect rollout:

1. **Volume arrives before tooling.** From the moment Agent Architect activates, violations accumulate. Without a query interface deployed alongside the agent, the violation register is a write-only system — data collected but not consumable. Engineering managers inherit new architectural debt visibility without the means to act on it.

2. **Audit obligations are immediate.** Technical auditors (Taylor) must be able to demonstrate violation traceability on demand. A query interface transforms the violation register from a passive archive into an active compliance instrument, directly satisfying FR-029 and the audit traceability success criteria established in the PRD.

This feature does not expand the agent's detection or ADR generation capabilities. It makes the data those capabilities already produce accessible, searchable, and actionable for the humans accountable for architectural health.

---

## Functional Requirements

### Query Interface — Access and Authorization

**FR-VRQ-001** — The query interface shall be accessible only to users with an authorized role: Enterprise Architect, Engineering Manager, or Technical Auditor. Developers and other users shall not have access to the query interface. Read access to individual ADR pages in Confluence (governed by Confluence permissions) remains separate from query interface access.

**FR-VRQ-002** — The query interface shall display only violation records associated with projects the requesting user is authorized to view, as determined by their project-level authorization assignments. A user authorized on Project A shall not see violations from Project B unless also authorized on Project B.

**FR-VRQ-003** — The query interface shall require no separate login beyond the user's existing authenticated session in the agent's operating environment. Authorization is inherited from the user's role assignment in the Agent Architect configuration.

### Query Filters

**FR-VRQ-004** — The query interface shall support filtering violations by **time range**, defined as the date and time the violation was first detected. Users shall be able to specify an explicit start date, an explicit end date, or both as range boundaries.

**FR-VRQ-005** — The query interface shall support filtering violations by **practice domain**, with options corresponding exactly to the five domains maintained in the skills library: API Design, Architecture Style, Data Modeling, DBMS Selection, and Search Engine Selection. A user shall be able to select one, multiple, or all domains in a single query.

**FR-VRQ-006** — The query interface shall support filtering violations by **severity level**: Critical, Major, or Advisory. A user shall be able to select one, multiple, or all severity levels in a single query.

**FR-VRQ-007** — The query interface shall support filtering violations by **project**, where the project list is drawn from the set of projects connected to the Agent Architect instance. A user shall be able to select one, multiple, or all projects they are authorized to view.

**FR-VRQ-008** — The query interface shall support filtering violations by **status**, with status values matching those defined in FR-026 and FR-027 of the PRD: Open, Open — Blocked, Open — Overridden, and Resolved. A user shall be able to select one, multiple, or all status values.

**FR-VRQ-009** — All five filter dimensions (time range, domain, severity, project, status) shall be combinable in a single query. Combining filters shall apply AND logic — results must satisfy all active filter conditions simultaneously.

**FR-VRQ-010** — When no filters are applied, the query interface shall display all violations the requesting user is authorized to view, ordered by detection timestamp descending (most recent first).

**FR-VRQ-011** — Applied filters shall persist within a user's session so that navigating to a violation detail and returning to the query results does not reset the active filter state.

### Query Results

**FR-VRQ-012** — Each violation record returned in query results shall display, at minimum, the following fields: Violation ID, Project Name, Practice Name, Domain, Severity, Detection Timestamp, Current Status, and a direct link to the associated ADR in Confluence.

**FR-VRQ-013** — Query results shall indicate the total count of records matching the applied filters, visible without requiring the user to paginate through all results.

**FR-VRQ-014** — Query results shall be sortable by any of the following fields: Detection Timestamp, Severity (ordered Critical → Major → Advisory), Status, Project Name, and Domain. Default sort is Detection Timestamp descending.

**FR-VRQ-015** — When a query returns zero results, the interface shall display a clear message indicating that no violations match the applied filters, distinguishing this state from a system error.

**FR-VRQ-016** — Query results shall be paginatable. The number of results displayed per page shall be configurable by the user within a defined range. [NEEDS CLARIFICATION — see OQ-VRQ-001]

### Violation Detail View

**FR-VRQ-017** — A user shall be able to select any violation record from the results list to view its full detail record without leaving the query interface.

**FR-VRQ-018** — The violation detail view shall display all fields present in the violation register entry for that record, including: the violated practice name and description, the source artifact that triggered the evaluation (spec ID, PR number, or Claude session ID), the ADR identifier and direct Confluence link, the evaluation timestamp, the detection timestamp, the full history of status transitions with timestamps and actor identities (e.g., who performed an override and when), and the override justification if applicable.

**FR-VRQ-019** — The violation detail view shall display the compliance severity classification rationale — specifically, why the agent assigned the given severity level — sourced from the agent's stored reasoning chain for that evaluation.

### Export

**FR-VRQ-020** — Authorized users shall be able to export the results of any query (with all active filters applied) as a structured, portable data file suitable for use in reporting tools. The export shall include all fields displayed in the query results plus all fields in FR-VRQ-018. [NEEDS CLARIFICATION — see OQ-VRQ-002]

**FR-VRQ-021** — Export operations shall be logged in the agent's audit log, recording the requesting user's identity, the filters applied, the timestamp, and the number of records exported.

**FR-VRQ-022** — An export shall reflect the state of violation records at the moment the export is initiated. Subsequent changes to violation records shall not alter an already-generated export.

### Consistency and Freshness

**FR-VRQ-023** — Violation records displayed in the query interface shall reflect the current state of the violation register. Any status update made by the agent (e.g., a violation marked Resolved when a PR is remediated) shall be reflected in query results within a bounded delay. [NEEDS CLARIFICATION — see OQ-VRQ-003]

**FR-VRQ-024** — The query interface shall display the timestamp at which the violation register was last synchronized, so users can assess the currency of the data they are viewing.

**FR-VRQ-025** — The query interface shall remain available and return results from its last known register state when the underlying Confluence service is temporarily unavailable, displaying a visible degraded-mode indicator.

---

## User Stories

### Epic: Violation Register Query Interface

---

**US-VRQ-001** *(P1)*
As **Sam (Engineering Manager)**, I want to filter the violation register by project and status so that I can see all open architectural violations across my teams in a single view without reading individual ADR pages.

**US-VRQ-002** *(P1)*
As **Taylor (Technical Auditor)**, I want to filter violations by time range and severity so that I can identify all Critical and Major violations detected during an audit period and confirm each has a recorded resolution or override.

**US-VRQ-003** *(P1)*
As **Alex (Enterprise Architect)**, I want to filter violations by domain so that I can assess whether a specific practice area (e.g., API Design) is a systemic problem across teams or isolated to one project.

**US-VRQ-004** *(P1)*
As **Taylor (Technical Auditor)**, I want to export filtered query results as a structured file so that I can include violation evidence in audit reports without manually transcribing data from Confluence pages.

**US-VRQ-005** *(P2)*
As **Sam (Engineering Manager)**, I want to view the full detail of a specific violation — including its override history and the originating artifact — so that I can understand the full context of an architectural decision and its resolution path.

**US-VRQ-006** *(P2)*
As **Alex (Enterprise Architect)**, I want to combine filters across time range, domain, severity, and project simultaneously so that I can answer precise questions like "how many Major API Design violations occurred in Project X in Q3" without running multiple separate queries.

**US-VRQ-007** *(P2)*
As **Sam (Engineering Manager)**, I want my active filters to persist when I navigate from the results list to a violation detail and back so that I do not lose my query context when investigating individual records.

**US-VRQ-008** *(P2)*
As **Taylor (Technical Auditor)**, I want the query interface to show me the total count of records matching my filters so that I can confirm completeness of coverage before generating an audit report.

**US-VRQ-009** *(P3)*
As **Alex (Enterprise Architect)**, I want to sort query results by severity so that the most impactful violations appear at the top of my results, regardless of when they were detected.

**US-VRQ-010** *(P3)*
As **Sam (Engineering Manager)**, I want the interface to display a clear state when no violations match my filters so that I can distinguish "no violations exist" from a system error or data access problem.

**US-VRQ-011** *(P3)*
As **Taylor (Technical Auditor)**, I want each exported record to include the agent's severity rationale so that I can justify to auditors why a specific decision was classified at a given severity level.

---

## User Scenarios & Acceptance Criteria

---

### Scenario 1: Engineering Manager Reviews Open Violations Across Projects

**Story Reference:** US-VRQ-001

> **Given** Sam is authenticated and authorized as Engineering Manager on Projects A, B, and C
> **When** Sam opens the query interface, applies the Project filter to select Projects A, B, and C, and applies the Status filter to select "Open" and "Open — Overridden"
> **Then** the interface returns all violation records from those projects with those statuses, displays the total count of matching records, and presents each record with its Violation ID, Practice Name, Domain, Severity, Detection Timestamp, Status, and a link to the associated ADR in Confluence.

**Verification:**
- Results contain only records from Projects A, B, and C (no records from Project D appear even if Sam is also authenticated in the broader system)
- Results contain only records with status "Open" or "Open — Overridden" (no Resolved records appear)
- The displayed total count matches the actual count of returned records
- Every result row includes a working Confluence ADR link
- Results are ordered by Detection Timestamp descending by default

---

### Scenario 2: Auditor Queries Critical Violations Within an Audit Period

**Story Reference:** US-VRQ-002, US-VRQ-008

> **Given** Taylor is authenticated as Technical Auditor and an audit covers the period January 1 to March 31
> **When** Taylor sets the time range filter to January 1 – March 31, sets the severity filter to "Critical," and submits the query
> **Then** the interface returns all Critical violations detected within that date range across all projects Taylor is authorized to view, and displays the total record count prominently.

**Verification:**
- No violations detected before January 1 or after March 31 appear in results
- No non-Critical violations appear in results
- The total count is displayed without requiring Taylor to paginate through all results
- Results for violations with status "Open — Blocked" are included (Critical violations that were never overridden or remediated)

---

### Scenario 3: Auditor Exports Filtered Results for Audit Report

**Story Reference:** US-VRQ-004, US-VRQ-011

> **Given** Taylor has applied filters (time range: Q3, severity: Critical and Major) and the results show 14 matching violations
> **When** Taylor initiates an export
> **Then** a structured data file is generated containing all 14 violation records, each including the full detail fields defined in FR-VRQ-018 and the severity rationale from the agent's reasoning chain, and the export action is recorded in the agent's audit log.

**Verification:**
- The exported file contains exactly 14 records — no more, no fewer — matching the filtered state at the moment of export
- Each exported record contains: Violation ID, Project, Practice Name, Domain, Severity, Severity Rationale, Detection Timestamp, Current Status, Status transition history, Source artifact reference, ADR Confluence link
- The agent audit log records Taylor's user identity, the filters applied, the timestamp, and "14 records exported"
- A subsequent status change to one of the 14 violations does not alter the already-generated export file

---

### Scenario 4: Manager Views Full Violation Detail Including Override History

**Story Reference:** US-VRQ-005, US-VRQ-007

> **Given** Sam has query results visible with Project filter active showing 8 violations
> **When** Sam selects one violation record that has status "Open — Overridden" to view its detail
> **Then** the detail view shows: all standard fields, the override history (Alex's name, timestamp, and written justification), the originating GitLab PR number as the source artifact reference, and the ADR identifier with a working Confluence link. When Sam navigates back to the results list, the Project filter remains active and the same 8 results are still displayed.

**Verification:**
- The detail view displays override actor identity, override timestamp, and override justification text as separate, labeled fields
- The source artifact field identifies this as a GitLab PR and includes the PR identifier
- Returning from detail view does not reset the active Project filter
- The same 8 results are visible upon return without resubmitting the query

---

### Scenario 5: Architect Runs a Combined Multi-Dimension Query

**Story Reference:** US-VRQ-006

> **Given** Alex is authenticated as Enterprise Architect and wants to know the number of Major API Design violations in Project X during Q3
> **When** Alex applies all four filters simultaneously: Time Range = July 1 – September 30, Domain = API Design, Severity = Major, Project = Project X
> **Then** the interface returns only records satisfying all four conditions and displays the total count.

**Verification:**
- No records appear that fall outside the July 1 – September 30 range
- No records from domains other than API Design appear
- No Critical or Advisory violations appear
- No records from projects other than Project X appear
- The total count displayed reflects the intersection of all four filters (AND logic confirmed)

---

### Scenario 6: No Results State Is Clear and Distinguishable

**Story Reference:** US-VRQ-010

> **Given** Alex applies filters that are valid but match no existing violation records (e.g., a domain where no violations have been detected)
> **When** the query is submitted
> **Then** the interface displays a clear message stating no violations match the applied filters — this message is visually and textually distinct from any error state.

**Verification:**
- A human-readable message is displayed that does not resemble a system error notification
- The total count indicator shows "0" rather than being absent or blank
- No partial or incorrect records are displayed
- The applied filters remain visible so Alex can confirm the query was interpreted correctly

---

### Scenario 7: Interface Remains Available During Confluence Outage

**Story Reference:** FR-VRQ-025

> **Given** the Confluence service becomes temporarily unavailable
> **When** Sam submits a query through the interface
> **Then** the interface returns results from its last known register state, displays a visible indicator that data may not reflect the most recent changes, and clearly shows the timestamp of the last successful synchronization.

**Verification:**
- Sam receives query results rather than an error page
- A visible degraded-mode indicator is present on the interface (not just a console log)
- The last-synchronization timestamp is displayed
- Once Confluence becomes available again, the interface returns to normal operation and the degraded-mode indicator is removed

---

## Success Criteria

### Adoption and Completeness

| Metric | Target |
|---|---|
| Percentage of authorized users (Engineering Managers, Auditors, Architects) who can successfully execute a multi-filter query without assistance within their first session | ≥ 90% |
| Percentage of violation records created by the agent that are retrievable via the query interface | 100% |
| Maximum time from violation detection to the record being queryable in the interface | Within the data freshness SLA defined in OQ-VRQ-003 |

### Audit and Compliance Effectiveness

| Metric | Target |
|---|---|
| Time for a Technical Auditor to locate and export all Critical violations for a specified project and time range | ≤ 5 minutes from opening the interface |
| Percentage of audit requests that can be fully satisfied using exported query results without requiring manual Confluence page review | ≥ 90% |
| Exported records that contain all required fields (as defined in FR-VRQ-018) | 100% |

### Query Accuracy

| Metric | Target |
|---|---|
| Records incorrectly included in a filtered result (false positives — records that should not match the applied filters) | 0% |
| Records incorrectly excluded from a filtered result (false negatives — records that should match but do not appear) | 0% |
| Queries returning stale status for a violation whose status was updated by the agent within the freshness window | 0 occurrences after the freshness window has elapsed |

### User Experience

| Metric | Target |
|---|---|
| Engineering Manager–reported time saved per week compared to manually reviewing individual ADR pages for violation status | Measurable reduction reported within 30 days of rollout |
| User satisfaction score (Engineering Manager and Auditor survey) for the query interface's ability to answer their most common violation tracking questions | ≥ 4/5 |
| Sessions where active filters are lost unexpectedly during normal navigation | 0 |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-VRQ-01 | The violation register is the Agent Architect's internal record of violations, distinct from Confluence ADR pages; the query interface reads from the register, not from Confluence page scraping | If violations are stored only in Confluence with no structured register, a register data layer must be designed before this feature can be built |
| A-VRQ-02 | Authorized roles (Enterprise Architect, Engineering Manager, Technical Auditor) are already defined in the Agent Architect configuration per the PRD; no new role management capability is required as part of this feature | If roles do not yet exist in the system, role management must be scoped into this feature or a prerequisite feature |
| A-VRQ-03 | Project authorization for query access aligns with the same project-level authorization already governing which violations a user can view in Confluence; no separate project access model is required | If Confluence permissions and agent project permissions are managed independently, an authorization mapping layer is needed |
| A-VRQ-04 | "Practice domain" filter options are fixed to the five domains in the skills library (API Design, Architecture Style, Data Modeling, DBMS Selection, Search Engine Selection); if the skills library adds or removes domains, the filter options update accordingly without requiring a separate interface change | If domain management is a manual configuration step for the interface, filter options could become stale when the skills library is updated |
| A-VRQ-05 | The five filter dimensions (time range, domain, severity, project, status) cover the filtering needs of all three authorized personas; no additional filter dimensions (e.g., by originating spec author or by ADR template version) are required for v1 | Additional filter dimensions increase query interface scope and data model requirements |
| A-VRQ-06 | The violation register records status transitions as an ordered history (not just current state), enabling the detail view to display the full transition timeline as specified in FR-VRQ-018 | If only current status is stored, historical context (e.g., when a violation moved from Blocked to Overridden) is unavailable and the detail view is reduced in value |
| A-VRQ-07 | Export volume is bounded by the number of violations in the authorized user's scope; no single export will contain a number of records that would make generation impractical within a reasonable waiting period | If violation volume reaches a scale where exports require background processing, a job-queue and notification model is needed for exports |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Violation status modification** — The query interface is read-only. Users cannot change violation status (e.g., mark as Resolved or add an override) through the query interface. Status changes remain the exclusive function of Agent Architect's evaluation and override workflows.
2. **ADR content editing** — The interface provides links to ADRs in Confluence but does not render or allow editing of ADR content. ADR management follows the create-only ADR policy established in the project constitution.
3. **Aggregate trend reporting and dashboards** — Periodic architectural health summary reports (FR-030) and trend visualizations are a separate feature. This feature provides record-level query access, not time-series analytics or dashboard charts.
4. **Violation creation or manual entry** — The query interface does not allow users to create, fabricate, or manually enter violation records. All records originate exclusively from agent evaluations.
5. **Developer access** — Developers (Jordan persona) are not authorized to access the violation register query interface. They receive violation feedback through GitLab comments and ADR notifications per the existing agent workflow.
6. **Cross-instance querying** — If multiple Agent Architect instances are deployed (e.g., one per environment), this feature queries only the instance the user is connected to. Cross-instance federation is not in scope.
7. **Per-project custom practice library queries** — Per project-level overrides being out of scope for v1 (PRD Out of Scope item 3), the domain filter reflects only the enterprise-wide skills library.
8. **Notification configuration** — This feature does not introduce any new notification or subscription capability (e.g., "alert me when a new violation matching my saved filter appears"). Notifications are governed by FR-022 of the PRD.
9. **Violation remediation workflow** — The interface surfaces which violations are open; it does not provide a workflow for assigning, tracking, or managing the remediation work. Remediation status is updated by the agent when it detects a compliant re-evaluation, not through this interface.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-VRQ-001 | What is the maximum number of violation records a single authorized user is expected to query in a single result set, and what is the acceptable page size range? The answer determines whether pagination is a UI convenience or a performance necessity, and what the default and maximum page size values should be. | **[NEEDS CLARIFICATION]** If violation volume is expected to remain in the hundreds, pagination defaults are a UX preference; if thousands of records are expected within a single user's authorized scope, pagination directly affects interface performance and usability design | Engineering Manager + Enterprise Architect |
| OQ-VRQ-002 | What structured file format is required for exports? Different audit tools and reporting platforms accept different formats, and enterprise requirements may mandate a specific format (e.g., CSV, structured JSON, or PDF with formatting). | **[NEEDS CLARIFICATION]** The format determines whether the export is machine-consumable for downstream tools (JSON/CSV) or human-presentable for direct audit submission (formatted report); these are materially different outputs with different implementation needs | Technical Auditor + Enterprise Architect |
| OQ-VRQ-003 | What is the maximum acceptable delay between an agent status update to a violation record (e.g., a violation transitioning from Open to Resolved) and that updated status being visible in the query interface? The current constitution and PRD do not specify a freshness SLA for the violation register. | **[NEEDS CLARIFICATION]** Near-real-time freshness (seconds) requires a different data synchronization architecture than eventual consistency with a defined lag (e.g., 5 minutes); this decision affects both architecture and the reliability of audit queries during active remediation cycles | Enterprise Architect + Engineering Manager |

---

*Document prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented above and subject to revision upon stakeholder review. Constitution constraints (read-only agent access, create-only ADR policy, role-based authorization, immutable audit logging) are reflected throughout this specification.*