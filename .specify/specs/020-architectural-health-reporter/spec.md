# Feature Specification: Architectural Health Reporter

**Feature ID:** FEAT-AHR-001
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`
**Linked Requirements:** FR-029, FR-030, NFR-004, US-013, US-014

---

## Overview

### Context & Problem Being Solved

Agent Architect detects violations and generates ADRs at the moment of individual decisions. What it currently lacks is a synthesized view across all decisions over time. Individual ADRs answer "was this decision compliant?" — they do not answer "how healthy is our architectural practice this quarter?" or "which domains are generating the most debt?"

Engineering managers and enterprise architects today must manually query the violation register, cross-reference ADRs, and construct their own picture of systemic compliance health. This is time-consuming, inconsistent, and typically done reactively — after a delivery incident reveals a pattern that was visible in the data all along.

The Architectural Health Reporter closes this gap by aggregating violation and compliance data across all five practice domains — API Design, Architecture Style, Data Modeling, DBMS Selection, and Search Engine Selection — and producing structured, navigable reports published directly to Confluence on a configurable schedule.

### Why This Feature Matters Now

Three conditions make this capability urgent at this stage of the product:

1. **Volume justifies aggregation.** Once Agent Architect is operating across multiple projects, the volume of ADRs and violations grows beyond what any individual can synthesize manually. Without aggregated reporting, the violation register becomes a data lake with no navigation layer.

2. **Compliance audits require trend evidence.** Point-in-time ADRs satisfy the question "did you document this decision?" Trend reports satisfy the harder auditor question: "are your teams improving?" Neither auditors nor engineering leadership can demonstrate governance maturity without longitudinal compliance data.

3. **Prevention requires early pattern detection.** Unresolved CRITICAL violations and deteriorating compliance rates in specific domains are leading indicators of delivery risk. A weekly report surfacing these patterns gives engineering managers the runway to intervene before the risk materializes — which is precisely the outcome Sam (Engineering Manager) requires per US-013.

---

## Functional Requirements

### Report Generation

**FR-AHR-001** — The system shall generate an Architectural Health Report on a configurable recurring schedule, with configuration options for frequency (daily, weekly, bi-weekly, monthly) and time of generation.

**FR-AHR-002** — The schedule configuration shall be modifiable by an authorized enterprise architect without requiring a system deployment.

**FR-AHR-003** — The system shall support on-demand report generation initiated by an authorized user, independent of the scheduled cycle.

**FR-AHR-004** — Each report shall cover a defined reporting period, configurable as a rolling window (e.g., last 7 days, last 30 days) or a fixed calendar period (e.g., current sprint, current month).

**FR-AHR-005** — The reporting period for each generated report shall be explicitly stated within the report content.

**FR-AHR-006** — The system shall generate one report per configured report scope. Report scope shall be configurable as: all connected projects (global), a single project, or a defined group of projects.

### Report Content — Violation Trends

**FR-AHR-007** — Each report shall include a violation trend section presenting the total count of violations detected during the reporting period, broken down by severity (CRITICAL, MAJOR, MINOR).

**FR-AHR-008** — The violation trend section shall compare the current reporting period's violation counts to the immediately preceding equivalent period, with the direction and magnitude of change explicitly stated (increase, decrease, or no change).

**FR-AHR-009** — Each report shall include a dedicated section listing all CRITICAL violations with status "Open" or "Open — Blocked" that exist as of the report generation time, regardless of when they were first detected.

**FR-AHR-010** — Each unresolved CRITICAL violation entry in the report shall include: the associated ADR identifier, the violated practice name, the domain, the originating project, the date first detected, the elapsed time since detection, and the current status.

**FR-AHR-011** — The report shall separately list CRITICAL violations that were overridden during the reporting period, including the override authority and timestamp, so that accepted exceptions are visible alongside unresolved items.

**FR-AHR-012** — The report shall include a violation age distribution — a view of how long open violations (across all severities) have remained unresolved, expressed in defined age bands (e.g., 0–7 days, 8–30 days, 31–90 days, 90+ days).

### Report Content — Domain Compliance Rates

**FR-AHR-013** — Each report shall include a compliance rate for each of the five practice domains: API Design, Architecture Style, Data Modeling, DBMS Selection, and Search Engine Selection.

**FR-AHR-014** — Domain compliance rate shall be calculated as the percentage of evaluations within that domain during the reporting period that produced no violations, expressed as a percentage rounded to one decimal place.

**FR-AHR-015** — Domains for which no evaluations occurred during the reporting period shall be reported as "No Activity" rather than 0% or 100%, to avoid misleading compliance signals.

**FR-AHR-016** — The compliance rate for each domain shall include the absolute evaluation count (numerator and denominator) alongside the percentage, so the statistical basis of the rate is transparent.

**FR-AHR-017** — Each domain compliance rate shall be compared to the equivalent rate from the immediately preceding period, with the direction of change stated.

**FR-AHR-018** — The report shall identify the single domain with the lowest compliance rate during the reporting period as the "Domain of Concern," with a count of its open violations, to direct attention to the highest-risk area.

### Report Content — Summary and Status

**FR-AHR-019** — Each report shall open with an executive summary section containing: total ADRs generated in the period, total violations detected, total violations resolved, count of unresolved CRITICAL violations, and an overall compliance rate across all domains combined.

**FR-AHR-020** — The report shall include a status indicator for the overall architectural health, derived from configurable thresholds applied to the unresolved CRITICAL violation count and the overall compliance rate. Status values shall be: **Healthy**, **Attention Required**, and **Critical Risk**.

**FR-AHR-021** — The thresholds that determine the health status indicator shall be configurable by an authorized enterprise architect without requiring a system deployment.

**FR-AHR-022** — The report shall include a section listing all violations that transitioned to "Resolved" during the reporting period, crediting the associated ADR and remediation date, to acknowledge improvement alongside risk.

### Confluence Publication

**FR-AHR-023** — Each generated report shall be published as a Confluence page in the designated architectural governance space, in a navigable page hierarchy organized by report scope and reporting period.

**FR-AHR-024** — Each report page shall be a new, distinctly titled page — not an overwrite of the previous report — so that historical reports are retained and individually navigable.

**FR-AHR-025** — The Confluence page hierarchy for reports shall be consistent and configurable, enabling navigation by project, by time period, and by health status.

**FR-AHR-026** — Each report page shall include forward and backward navigation links to the immediately preceding and immediately following reports within the same scope, when those reports exist.

**FR-AHR-027** — Each violation entry and ADR reference within the report shall be a navigable Confluence link to the corresponding ADR page, so readers can move from summary to detail without search.

**FR-AHR-028** — If Confluence is unavailable at the scheduled publication time, the same retry and stakeholder notification behavior defined in FR-023 of the PRD shall apply to report publication without separate configuration.

### Notifications

**FR-AHR-029** — Upon successful report publication, the system shall notify designated stakeholders via the configured notification channel with a summary containing: the report title, the health status indicator, the count of unresolved CRITICAL violations, and a direct link to the Confluence report page.

**FR-AHR-030** — Stakeholder recipients for report notifications shall be configurable per report scope (global, project, project group) by an authorized enterprise architect.

**FR-AHR-031** — When the health status indicator is "Critical Risk," the report notification shall be escalated — delivered to a configurable escalation recipient list in addition to the standard stakeholder list.

**FR-AHR-032** — An on-demand report shall trigger the same stakeholder notification as a scheduled report, with the report labeled as "On-Demand" to distinguish it from scheduled publications.

### Auditability

**FR-AHR-033** — Every report generation event (scheduled or on-demand) shall be logged with: the initiating trigger (schedule or user identity), the report scope, the reporting period covered, the generation timestamp, and the publication outcome.

**FR-AHR-034** — Each published report shall record the version of the skills library that was current at the time of report generation, so compliance rates are interpretable in the context of the standards in effect.

**FR-AHR-035** — The data used to compute each report — the set of ADR identifiers and violation register entries included — shall be recorded alongside the report so that results are reproducible and auditable.

---

## User Stories

### Epic 4: Reporting & Oversight

---

**US-AHR-001** *(P1)*
As **Sam (Engineering Manager)**, I want a scheduled architectural health report delivered to my team's communication channel so that I can monitor compliance trends without logging into multiple systems or manually querying the violation register.

---

**US-AHR-002** *(P1)*
As **Alex (Enterprise Architect)**, I want the report to show domain-level compliance rates with period-over-period comparison so that I can identify which practice domains are degrading and prioritize standards reinforcement accordingly.

---

**US-AHR-003** *(P1)*
As **Taylor (Technical Auditor)**, I want historical architectural health reports retained as individual Confluence pages so that I can demonstrate compliance trends over time during an audit without reconstructing data from raw ADR logs.

---

**US-AHR-004** *(P1)*
As **Sam (Engineering Manager)**, I want the report to surface all unresolved CRITICAL violations in one place, with elapsed time since detection, so that I can identify which blockers have been open longest and escalate accordingly.

---

**US-AHR-005** *(P2)*
As **Alex (Enterprise Architect)**, I want to generate an on-demand report at any time, independent of the schedule, so that I can produce a compliance snapshot for an unplanned stakeholder review or architectural governance meeting.

---

**US-AHR-006** *(P2)*
As **Sam (Engineering Manager)**, I want the report to include a clear overall health status indicator (Healthy / Attention Required / Critical Risk) so that I can assess architectural risk at a glance without reading the full report in every cycle.

---

**US-AHR-007** *(P2)*
As **Taylor (Technical Auditor)**, I want each violation entry in the report to link directly to its ADR in Confluence so that I can navigate from a summary trend to the specific documented decision without a separate search.

---

**US-AHR-008** *(P2)*
As **Alex (Enterprise Architect)**, I want to configure report schedule, scope, and health status thresholds without a code deployment so that governance reporting keeps pace with organizational changes.

---

**US-AHR-009** *(P2)*
As **Riley (Product Owner)**, I want the executive summary of the health report to show which projects carry unresolved CRITICAL violations so that I can factor architectural risk into feature prioritization conversations with engineering managers.

---

**US-AHR-010** *(P3)*
As **Sam (Engineering Manager)**, I want the report to include a "Domain of Concern" callout identifying the lowest-compliance domain so that my team's remediation effort is directed to the highest-risk area without requiring me to interpret the full domain table.

---

**US-AHR-011** *(P3)*
As **Alex (Enterprise Architect)**, I want the report to acknowledge violations resolved during the period so that remediation effort is visible and teams are recognized for addressing technical debt — not only penalized for creating it.

---

**US-AHR-012** *(P3)*
As **Taylor (Technical Auditor)**, I want each report page to state the skills library version in effect at generation time so that compliance rates can be interpreted correctly when standards have changed between reporting periods.

---

## User Scenarios & Acceptance Criteria

---

### Scenario 1: Scheduled Report Published — Mixed Compliance

**Story Reference:** US-AHR-001, US-AHR-002, US-AHR-006

> **Given** Agent Architect has been operating for 30 days across three connected projects, with the report schedule configured for weekly publication every Monday covering the prior 7 days
> **When** Monday arrives and the scheduled generation trigger fires
> **Then** the system generates a report covering the prior 7-day window, computes domain compliance rates for all five practice domains, computes period-over-period change vs. the previous 7 days, assigns an overall health status, publishes a new Confluence page in the configured hierarchy, and notifies designated stakeholders.

**Verification:**
- A new Confluence report page exists in the correct hierarchy with a title reflecting the reporting period
- The report contains an executive summary with total ADRs, total violations, and overall compliance rate
- All five practice domains appear in the compliance section; domains with no activity show "No Activity" — not a percentage
- Each active domain shows evaluation count alongside the percentage
- Period-over-period comparison is present for each domain with active evaluations in both periods
- An overall health status indicator (Healthy / Attention Required / Critical Risk) is present
- Stakeholder notification is delivered with the health status and a direct Confluence link

---

### Scenario 2: Unresolved CRITICAL Violations Surface in Report

**Story Reference:** US-AHR-004, US-AHR-009

> **Given** two CRITICAL violations are open across two different projects — one detected 45 days ago (status: Blocked, awaiting override) and one detected 6 days ago (status: Blocked, notified)
> **When** the scheduled report is generated
> **Then** both violations appear in the unresolved CRITICAL violations section regardless of when they were first detected, each entry includes the ADR identifier, practice name, domain, project name, detection date, elapsed days, and current status, and the executive summary states the count of unresolved CRITICALs as 2.

**Verification:**
- Both violations appear in the report's unresolved CRITICAL section
- Elapsed time for the 45-day violation reads 45 days (or the accurate count at generation time), not 6
- Each violation entry contains all six required fields: ADR ID, practice name, domain, project, detection date, elapsed time, current status
- Executive summary count of unresolved CRITICALs matches the count in the detail section
- If configured thresholds place 2 unresolved CRITICALs in "Critical Risk," the health status reflects that; if thresholds place it in "Attention Required," that is reflected instead — the threshold configuration is deterministic

---

### Scenario 3: Critical Risk Health Status Triggers Escalation

**Story Reference:** US-AHR-006, FR-AHR-031

> **Given** the health status thresholds are configured such that ≥ 3 unresolved CRITICAL violations triggers "Critical Risk" status, and the current report contains 4 unresolved CRITICALs
> **When** the report is published
> **Then** the health status indicator in the report reads "Critical Risk," the standard stakeholder notification is sent, AND an escalation notification is sent to the separately configured escalation recipient list.

**Verification:**
- Report page health status indicator reads "Critical Risk"
- Standard stakeholder notification is sent to the standard list
- Escalation notification is sent to the escalation list — not only the standard list
- Both notifications contain the health status, unresolved CRITICAL count, and Confluence link
- If the escalation list overlaps with the standard list, recipients on both lists receive one notification — not two

---

### Scenario 4: On-Demand Report Generated Outside Schedule

**Story Reference:** US-AHR-005, FR-AHR-032

> **Given** an architectural governance review is scheduled for this afternoon and Alex needs a current compliance snapshot not yet covered by the weekly schedule
> **When** Alex initiates an on-demand report generation for the global scope covering the last 30 days
> **Then** the system generates the report immediately, publishes it as a new Confluence page, labels it "On-Demand" in the title and executive summary, and sends the standard stakeholder notification labeled as "On-Demand."

**Verification:**
- Report is published as a new Confluence page — not replacing the most recent scheduled report
- Report title and executive summary contain a clear "On-Demand" label
- The reporting period stated in the report matches the 30-day window requested
- Stakeholder notification is labeled "On-Demand" to distinguish it from scheduled publications
- The on-demand generation event is logged with Alex's identity, scope, period, and outcome
- The next scheduled report still fires on its normal cadence — on-demand generation does not reset or skip the schedule

---

### Scenario 5: Violation Resolved — Remediation Visible in Report

**Story Reference:** US-AHR-011, US-AHR-002

> **Given** a MAJOR violation (non-standard API design pattern) was open from the prior reporting period, and during the current period the developer submitted a revised PR that the agent evaluated as compliant, updating the ADR status to "Accepted" and the violation register to "Resolved"
> **When** the next scheduled report is generated
> **Then** the violation no longer appears in the open violations list, it appears in the "Resolved This Period" section with the ADR identifier and resolution date, and the API Design domain compliance rate reflects the resolved state.

**Verification:**
- Violation does not appear in open violation counts for the current period
- "Resolved This Period" section exists and contains the entry with ADR ID and resolution date
- API Design domain compliance rate for the current period is higher than or equal to the prior period's rate (reflecting the remediation, assuming no new API violations in the same period)
- Violation register entry for this violation reads "Resolved" in the report's data

---

### Scenario 6: Domain With No Activity Handled Correctly

**Story Reference:** FR-AHR-015, US-AHR-002

> **Given** no specs or PRs involving Search Engine Selection were evaluated during the reporting period (zero evaluations in that domain)
> **When** the report is generated
> **Then** the Search Engine Selection domain row in the compliance table displays "No Activity" rather than a percentage, and the "Domain of Concern" designation is not assigned to a "No Activity" domain regardless of other domains' rates.

**Verification:**
- Search Engine Selection row contains "No Activity" — not 0%, not 100%, not a blank cell
- "Domain of Concern" is assigned to the lowest-compliance domain among domains with at least one evaluation
- If all five domains show "No Activity" for the period, the "Domain of Concern" section is omitted or states "Insufficient data for this period"

---

### Scenario 7: Historical Report Navigation

**Story Reference:** US-AHR-003, FR-AHR-024, FR-AHR-026

> **Given** 8 weeks of weekly scheduled reports have been published to Confluence for a single project
> **When** Taylor navigates to the Week 5 report
> **Then** the page exists independently (not overwritten by later reports), contains a navigation link to the Week 4 report and the Week 6 report, and all data in the Week 5 report reflects the state of violations and ADRs as of that report's generation time — not the current state.

**Verification:**
- Eight distinct Confluence pages exist, each titled with their respective reporting period
- Week 5 report contains a "Previous Report" link (→ Week 4) and a "Next Report" link (→ Week 6)
- Week 1 report has no "Previous Report" link (it is the first in the series)
- The most recent report has no "Next Report" link until a subsequent report is generated
- Violation counts and compliance rates in the Week 5 report match what was true at Week 5 generation time, not today

---

### Scenario 8: Report Generation When Confluence Is Unavailable

**Story Reference:** FR-AHR-028, US-AHR-001

> **Given** a scheduled report has been generated and is ready for publication, but Confluence is experiencing an outage
> **When** the publication attempt fails
> **Then** the system queues the report for retry at configured intervals, logs each retry attempt with outcome, does not generate a duplicate report on success, and notifies designated stakeholders if the delay exceeds the configured notification threshold.

**Verification:**
- Report generation and report publication are independent — the report is generated and held even when publication fails
- Retry attempts are individually logged with timestamps and failure reasons
- When Confluence recovers, the queued report is published exactly once — no duplicate pages
- The published report's stated generation timestamp reflects when it was generated, not when it was published (consistent with FR-023 in the PRD)
- Stakeholder notification of the delay is sent at the configured threshold, not immediately on first failure

---

## Success Criteria

### Adoption & Timeliness

| Metric | Target |
|---|---|
| Percentage of scheduled reports published within 15 minutes of their configured generation time | ≥ 95% |
| Time from on-demand report request to Confluence publication | ≤ 5 minutes |
| Percentage of reporting periods with a corresponding Confluence page (no silently skipped cycles) | 100% |
| Stakeholder notification delivered within 5 minutes of report publication | ≥ 95% |

### Report Completeness & Accuracy

| Metric | Target |
|---|---|
| Percentage of reports that contain all required sections (executive summary, domain compliance, unresolved CRITICALs, trend comparison, resolved violations) | 100% |
| Accuracy of unresolved CRITICAL violation count vs. violation register at time of generation | 100% — zero discrepancies |
| Domain compliance rates that correctly reflect the evaluation and violation records in the reporting period | ≥ 99% — verified by spot-check audit against raw ADR data |
| Period-over-period comparisons present for all domains with evaluations in both periods | 100% |

### Audit & Governance Value

| Metric | Target |
|---|---|
| Time for Taylor (Technical Auditor) to locate any historical report in Confluence by project and period | ≤ 2 minutes |
| Time to navigate from a violation entry in a health report to its corresponding ADR detail page | ≤ 3 clicks |
| Reports that pass enterprise audit review without requiring manual supplementation of trend data | ≥ 90% |
| Percentage of generated reports that record the skills library version in effect at generation | 100% |

### Stakeholder Experience

| Metric | Target |
|---|---|
| Engineering manager–reported usefulness of the report for identifying architectural risk before incidents (survey) | ≥ 4/5 |
| Percentage of "Critical Risk" health status reports that result in a documented management response (escalation, remediation plan, or override) within 5 business days | ≥ 80% — as a governance health indicator |
| Reduction in time engineering managers spend manually assembling compliance status for leadership reviews | Measurable reduction within 2 quarters of activation |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-AHR-01 | The violation register and ADR database maintained by Agent Architect are queryable by the reporting module in a structured, consistent format — no manual data extraction is required | If data access requires manual export, the reporting feature cannot be fully automated |
| A-AHR-02 | "Compliance rate" is defined as evaluations-without-violations divided by total evaluations for a domain in a period; evaluations where a domain was "not applicable" are excluded from both numerator and denominator | An alternative definition (e.g., weighted by severity) would require a separate compliance rate specification |
| A-AHR-03 | The notification channel already integrated with the agent (per PRD Assumption A-09) is sufficient for both violation alerts and report notifications; no additional notification integration is required | If the notification channel cannot support a separate report digest format, a second integration may be needed |
| A-AHR-04 | Report scope configurations (global, single project, project group) reflect the same project boundary definitions used elsewhere in Agent Architect — no new scoping taxonomy is introduced | Misalignment between reporting scope definitions and project definitions would produce inaccurate multi-project aggregations |
| A-AHR-05 | The configurable health status thresholds (for Healthy / Attention Required / Critical Risk) apply uniformly to all report scopes; per-project thresholds are not required in v1 | Organizations with significantly different risk tolerances per project cannot be fully served by the v1 threshold model |
| A-AHR-06 | Period-over-period comparison requires at least one prior report for the same scope and period length to exist; the first report in any series will state "No prior period data available" for trend comparisons | This is standard behavior and acceptable to primary personas |
| A-AHR-07 | On-demand report generation is restricted to authorized enterprise architects (same access level as library configuration) to prevent report volume noise from unrestricted use | If on-demand access should be broader, access control requirements expand |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Interactive dashboards** — The Architectural Health Reporter produces static Confluence pages. Real-time queryable dashboards, filterable charts, or interactive data exploration are not in scope for this feature.
2. **Per-developer compliance reporting** — Reports aggregate across projects and domains; individual developer compliance tracking, rankings, or attribution are not produced.
3. **Automated remediation recommendations** — The report surfaces violation trends and the "Domain of Concern"; it does not generate recommended remediation actions, suggested architectural changes, or task assignments.
4. **Report-triggered workflow automation** — The report notifies stakeholders; it does not automatically create GitLab issues, Jira tickets, or sprint backlog items based on violation data.
5. **Cost and performance trend reporting** — The report covers architectural compliance against practice standards; technology cost trends, performance benchmark trends, and infrastructure utilization trends are not in scope.
6. **Custom report templates** — The report structure is defined by this specification. User-configurable report templates or custom section ordering are not in scope for v1.
7. **Cross-organization benchmarking** — Reports reflect the organization's own compliance data only; comparison against industry benchmarks or other organizations is not in scope.
8. **Retroactive reporting periods** — Reports cover periods from Agent Architect's activation date forward, consistent with the PRD's Out of Scope item 10 (historical backfill). Reports cannot be generated for periods before the agent was active.
9. **Email delivery** — Report notifications are delivered through the configured team communication channel. Direct email distribution of report content or PDF export are not in scope.
10. **Intra-period report updates** — Once a report is published for a period, it is not updated if new ADRs or violation resolutions occur within that period. Only the next scheduled report reflects those changes.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-AHR-001 | Should the report treat a CRITICAL violation that was overridden (status: "Open — Overridden") as "resolved" for purposes of compliance rate calculation, or as a continuing open violation? An overridden CRITICAL represents a deliberate, documented exception — how it affects the compliance rate significantly changes the metric's meaning. **[NEEDS CLARIFICATION]** | Determines whether overrides improve the reported compliance rate or remain visible as permanent exceptions; impacts how engineering managers and auditors interpret the rate | Enterprise Architect + Technical Auditor |
| OQ-AHR-002 | When a project group scope is configured, should the domain compliance rate be a weighted aggregate (each evaluation counts equally regardless of project size) or an average of per-project rates (each project counts equally)? These produce different results when projects have significantly different evaluation volumes. **[NEEDS CLARIFICATION]** | Determines the statistical meaning of the compliance rate in multi-project reports; a small project with 100% compliance on 2 evaluations affects the aggregate differently under each approach | Enterprise Architect + Engineering Manager |
| OQ-AHR-003 | Should the configurable report schedule support timezone-aware scheduling (e.g., "every Monday 09:00 CET for EMEA teams") given that connected projects may span geographies? **[NEEDS CLARIFICATION]** | If timezone-aware scheduling is required, the schedule configuration model expands to include timezone as a mandatory field; if not, all schedules operate in a single system timezone, which may produce reports at inconvenient times for distributed teams | Engineering Manager + DevOps Engineer |

---

*Feature specification prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented and subject to revision upon stakeholder review. Open questions OQ-AHR-001 and OQ-AHR-002 carry material impact on compliance rate semantics and must be resolved before functional design begins.*