# Feature Specification: Remediation Detector

**Feature ID:** FEAT-ARCH-005
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

When Agent Architect detects an architectural violation and publishes an ADR with status `ACCEPTED_WITH_VIOLATIONS` or sets status `BLOCKED`, the decision record captures a moment in time — the state of the artifact at the point of first evaluation. Developers and architects then remediate the violation by revising the originating spec or pull request. Without a detection mechanism for that remediation, the ADR remains permanently in a violated state, the violation register remains permanently open, and the developer receives no confirmation that their corrective work was recognized.

This creates three compounding failures:

1. **False audit burden:** Auditors see open violations that have been resolved, inflating the apparent compliance risk of the project.
2. **Developer feedback gap:** Developers who remediate violations receive no signal that their correction was accepted, undermining the behavioral feedback loop that Agent Architect is designed to create.
3. **ADR record staleness:** The Confluence ADR — the institutional memory artifact — does not reflect current reality, which defeats its purpose as an authoritative source of truth.

The Remediation Detector closes this loop. It monitors pull requests that carry open violations, re-evaluates them when new changes arrive, determines which violations have been resolved, updates the violation register, and initiates publication of a supersession ADR that records the transition from violated to compliant.

### Why This Feature Matters Now

The value of the violation detection capability introduced in earlier features is contingent on this feature. Without remediation detection:

- The violation register grows without bound as an ever-accumulating list of open items, degrading its utility as a governance tool.
- Developers lose trust in the system because their corrective effort produces no visible acknowledgment.
- The constitution's Principle 6 ("ADRs Are Written Once, Amended Formally") creates a traceability obligation: when a decision changes, the record must change through a formal supersession chain — not through silent page edits or abandoned pages.

This feature fulfills the complete decision lifecycle: *detect → record → remediate → confirm*.

---

## Functional Requirements

### Trigger & Monitoring

**FR-RD-001** — The system shall monitor all pull requests that have at least one violation registered with status `OPEN` or `OPEN_BLOCKED` in the violation register.

**FR-RD-002** — When a new push event occurs on a monitored pull request (i.e., new commits are added to the PR branch), the system shall initiate a full architectural re-evaluation of the updated pull request artifact.

**FR-RD-003** — The re-evaluation triggered by FR-RD-002 shall apply the same impact classification logic as the initial evaluation; if the updated PR is reclassified as routine, the re-evaluation shall proceed regardless, because the PR is already registered as carrying open violations.

**FR-RD-004** — The system shall also monitor spec artifacts that carry open violations; when a spec is revised and re-submitted through the SDD workflow, the system shall initiate a full re-evaluation of the updated spec.

**FR-RD-005** — Re-evaluation shall be triggered only by explicit push events on the source artifact; the system shall not poll for changes on a time interval.

**FR-RD-006** — Each re-evaluation event shall be assigned a unique evaluation run identifier that links back to the original evaluation run in the activity log.

### Re-Evaluation Logic

**FR-RD-007** — The re-evaluation shall assess every practice domain that was evaluated in the original assessment, not only the domains that previously produced violations.

**FR-RD-008** — The re-evaluation shall use the same version of the enterprise skills library that was used for the original evaluation, unless the skills library has been updated since the original evaluation, in which case the re-evaluation shall use the current version and record the version change in the evaluation output.

**FR-RD-009** — The re-evaluation output shall produce a practice-by-practice comparison: for each practice previously evaluated, the system shall record whether the outcome changed (from `VIOLATED` to `PASSED`, from `PASSED` to `VIOLATED`, or `UNCHANGED`).

**FR-RD-010** — A practice shall be marked `RESOLVED` in the violation register only when the re-evaluation result for that specific practice changes from `VIOLATED` to `PASSED` with no new violation of that same practice detected in the updated artifact.

**FR-RD-011** — If the re-evaluation detects a new violation on a practice that previously passed, the system shall register a new violation entry in the violation register for that practice, linked to the updated artifact version, and follow the standard violation handling workflow for its severity level.

**FR-RD-012** — The re-evaluation shall complete and produce its output within the same latency SLA as the initial evaluation.

### Violation Register Updates

**FR-RD-013** — When a practice is marked `RESOLVED`, the violation register entry for that violation shall be updated with: the resolution timestamp, the evaluation run identifier that produced the resolution, and the artifact version (commit SHA or spec revision) that passed evaluation.

**FR-RD-014** — A violation shall remain in status `OPEN` in the violation register until either (a) re-evaluation marks it `RESOLVED` via FR-RD-010, or (b) an authorized architect manually overrides it with a recorded justification per FR-024 of the PRD.

**FR-RD-015** — When all open violations on a pull request are resolved in a single re-evaluation run, the violation register shall reflect full resolution immediately upon completion of that run — not after supersession ADR publication.

**FR-RD-016** — When only a subset of open violations on a pull request are resolved in a re-evaluation run, the violation register shall reflect partial resolution: resolved practices move to `RESOLVED`, remaining open practices remain `OPEN`.

**FR-RD-017** — The violation register shall preserve the full history of status transitions for each violation entry; status changes shall not overwrite previous states.

### Supersession ADR Publication

**FR-RD-018** — When at least one violation on a pull request transitions from `VIOLATED` to `RESOLVED` in a re-evaluation run, the system shall generate a supersession ADR.

**FR-RD-019** — The supersession ADR shall conform to the enterprise ADR template and shall contain at minimum: the unique ADR identifier (new, sequential), a `supersedes` reference to the original ADR identifier, the updated compliance status, the list of resolved violations with their resolution timestamps, the list of remaining open violations (if any), and the artifact version that passed evaluation.

**FR-RD-020** — The supersession ADR shall carry one of two statuses: `ACCEPTED` if all violations on the pull request are resolved, or `ACCEPTED_WITH_VIOLATIONS` if at least one violation remains open after the re-evaluation.

**FR-RD-021** — The original ADR in Confluence shall be updated to include a `superseded_by` reference linking to the new supersession ADR identifier and page. This is the only permitted update to a published ADR, consistent with the create-only policy — all substantive content changes live in the supersession ADR, not in the original.

**FR-RD-022** — Violation Notice sections in the supersession ADR shall clearly distinguish between violations that are `RESOLVED` (with resolution timestamp and artifact version) and violations that remain `OPEN`.

**FR-RD-023** — The supersession ADR shall be published to the same Confluence space and page hierarchy location as the original ADR, organized by the same project and date-based structure.

**FR-RD-024** — The Confluence publisher shall apply the same idempotency rules to supersession ADRs as to initial ADRs: if the same supersession ADR has already been published, a retry shall not create a duplicate page.

**FR-RD-025** — If a previously `BLOCKED` ADR has its `CRITICAL` violation resolved through re-evaluation, the system shall publish the supersession ADR automatically without requiring a new architect override, provided no new `CRITICAL` violations were introduced.

### Notifications

**FR-RD-026** — Upon completion of a re-evaluation, the system shall notify the developer who authored the pull request or spec of the outcome, specifying which violations were resolved and which remain open.

**FR-RD-027** — Upon publication of a supersession ADR that achieves full resolution (`ACCEPTED` status), the system shall notify all designated stakeholders for the project, including the responsible architect and engineering manager.

**FR-RD-028** — When partial resolution occurs (some violations resolved, some remain open), notifications shall be sent to the authoring developer with the partial resolution summary; stakeholders shall be notified only upon full resolution or upon supersession ADR publication.

**FR-RD-029** — If a re-evaluation introduces a new violation on a previously-passing practice, stakeholder notification shall follow the standard violation notification rules for the severity of the new violation.

### Auditability

**FR-RD-030** — Every re-evaluation event shall be logged in the agent activity log with: the triggering push event identifier, the pull request or spec identifier, the list of practices re-evaluated, the outcome for each practice, and the resulting violation register changes.

**FR-RD-031** — The activity log shall preserve a linkage between the original evaluation run and all subsequent re-evaluation runs for the same artifact, forming a traceable evaluation chain.

---

## User Stories

### Epic: Remediation Feedback Loop

**US-RD-001** *(P1)*
As **Jordan (Senior Developer)**, I want the agent to automatically re-evaluate my pull request when I push a fix for a flagged violation so that I receive confirmation that my correction was accepted without waiting for a manual review cycle.

**US-RD-002** *(P1)*
As **Taylor (Technical Auditor)**, I want the violation register to reflect resolved violations accurately and immediately so that I am not pursuing ghost violations during an audit and the compliance posture of the project is always current.

**US-RD-003** *(P1)*
As **Alex (Enterprise Architect)**, I want a supersession ADR to be automatically published when a violation is remediated so that the Confluence record reflects the current decision state and the resolution is formally traceable without requiring my manual intervention.

**US-RD-004** *(P2)*
As **Jordan (Senior Developer)**, I want to know when only some of my violations have been resolved after a push so that I understand exactly what remains to be fixed before my PR can reach full compliance.

**US-RD-005** *(P2)*
As **Sam (Engineering Manager)**, I want to be notified when a previously-blocked ADR achieves full resolution so that I know the compliance obstacle has been cleared and delivery can proceed without intervention.

**US-RD-006** *(P2)*
As **Alex (Enterprise Architect)**, I want the re-evaluation to flag any new violations introduced during a remediation attempt so that a developer cannot inadvertently introduce a new architectural problem while fixing an existing one.

**US-RD-007** *(P3)*
As **Taylor (Technical Auditor)**, I want each supersession ADR to reference the original ADR it supersedes, and the original ADR to reference its supersession, so that I can follow the complete decision history in Confluence without gaps in the audit trail.

**US-RD-008** *(P3)*
As **Alex (Enterprise Architect)**, I want re-evaluations to use the current version of the skills library when it has been updated since the original evaluation, with a clear record of the version change, so that remediating developers are assessed against the most current standards.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Developer Fully Remediates All Violations

**Story Reference:** US-RD-001, US-RD-002, US-RD-003

> **Given** a pull request exists with status `ACCEPTED_WITH_VIOLATIONS` and two open violations in the violation register — one for an API design practice and one for an architecture style practice
> **When** the developer pushes new commits to the PR branch that correct both violations
> **Then** the agent detects the push event, performs a full re-evaluation, marks both violations as `RESOLVED` in the violation register with resolution timestamps, generates a supersession ADR with status `ACCEPTED`, publishes the supersession ADR to Confluence, updates the original ADR with a `superseded_by` reference, and notifies the developer and designated stakeholders.

**Verification:**
- Violation register shows both violations as `RESOLVED` with timestamps and artifact version
- Supersession ADR exists in Confluence with status `ACCEPTED`
- Supersession ADR contains a `supersedes: [original-ADR-ID]` reference
- Original ADR in Confluence contains a `superseded_by: [new-ADR-ID]` reference
- No duplicate ADR pages exist for this PR
- Developer receives a resolution confirmation notification
- Stakeholders receive a full resolution notification

---

### Scenario 2: Developer Partially Remediates Violations

**Story Reference:** US-RD-004

> **Given** a pull request exists with two open violations — one for API versioning (Major) and one for event-driven coupling (Major)
> **When** the developer pushes commits that resolve the API versioning violation but do not address the event-driven coupling violation
> **Then** the agent performs a full re-evaluation, marks the API versioning violation as `RESOLVED`, leaves the event-driven coupling violation as `OPEN`, generates a supersession ADR with status `ACCEPTED_WITH_VIOLATIONS`, publishes it to Confluence, and notifies the developer of partial resolution with a clear statement of the remaining open violation.

**Verification:**
- Violation register reflects one `RESOLVED` entry and one remaining `OPEN` entry
- Supersession ADR status is `ACCEPTED_WITH_VIOLATIONS`
- Supersession ADR Violation Notice section shows API versioning as `RESOLVED` with timestamp and the event-driven coupling violation as `OPEN`
- Developer notification specifies which violation was resolved and which remains open
- Stakeholder full-resolution notification is NOT sent (one violation remains open)

---

### Scenario 3: Remediation Attempt Introduces a New Violation

**Story Reference:** US-RD-006, US-RD-002

> **Given** a pull request exists with one open violation for an API design practice
> **When** the developer pushes commits that resolve the original API design violation but simultaneously introduce a new violation of a DBMS selection practice
> **Then** the agent re-evaluates, marks the original API design violation as `RESOLVED`, registers a new violation for the DBMS selection practice with its appropriate severity, and follows standard violation handling for the new violation (including blocking behavior if the new violation is Critical).

**Verification:**
- Violation register shows the original violation as `RESOLVED`
- Violation register shows the new DBMS selection violation as `OPEN` (or `OPEN_BLOCKED` if Critical)
- Supersession ADR status reflects the presence of the new violation: `ACCEPTED_WITH_VIOLATIONS` or `BLOCKED`
- If the new violation is Critical, standard blocking and architect notification rules apply
- Developer notification clearly distinguishes the resolved practice from the newly-flagged practice

---

### Scenario 4: Previously Blocked ADR Achieves Full Resolution

**Story Reference:** US-RD-005

> **Given** a pull request exists with status `BLOCKED` due to a Critical violation, and the ADR has not been published to Confluence
> **When** the developer pushes commits that resolve the Critical violation, and the re-evaluation confirms no violations of any kind remain
> **Then** the agent marks the Critical violation as `RESOLVED`, generates a supersession ADR with status `ACCEPTED`, publishes the supersession ADR to Confluence automatically without requiring a new architect override, and notifies Alex and Sam that the block has been cleared and the ADR is now published.

**Verification:**
- The supersession ADR is published to Confluence without a manual override action
- ADR status is `ACCEPTED` (not `ACCEPTED_WITH_VIOLATIONS`)
- Alex and Sam receive a notification that the previously-blocked decision is now resolved and published
- Violation register entry transitions from `OPEN_BLOCKED` to `RESOLVED`
- The original blocked ADR (which was never published) is recorded in the agent activity log as `SUPERSEDED_BEFORE_PUBLICATION` and is not published to Confluence

---

### Scenario 5: Re-Evaluation with Updated Skills Library Version

**Story Reference:** US-RD-008

> **Given** a pull request with an open violation was originally evaluated against skills library version 2.1, and the skills library has since been updated to version 2.2 with a revised API design practice
> **When** the developer pushes new commits triggering re-evaluation
> **Then** the agent re-evaluates against the current library version 2.2, records the version change in the evaluation output, and the supersession ADR explicitly states that evaluation was performed against version 2.2 (not 2.1).

**Verification:**
- Supersession ADR contains `skills-library-version: 2.2`
- Original ADR's evaluation record shows `skills-library-version: 2.1`
- The version change is noted in the evaluation run log
- No discrepancy between the version stated in the ADR and the version actually used

---

### Scenario 6: Supersession ADR Publication Fails (Confluence Unavailable)

> **Given** all violations on a pull request have been resolved and a supersession ADR has been generated
> **When** Confluence is unavailable at the time of publication attempt
> **Then** the agent queues the supersession ADR for retry, logs the failure, and does not mark violations as `RESOLVED` in the externally-visible violation register until the supersession ADR is successfully published.

**Verification:**
- Violation register reflects `RESOLVED` status only after successful Confluence publication
- Retry attempts are logged with timestamps
- Stakeholder and developer notifications are sent only after successful publication
- Supersession ADR is published successfully when Confluence becomes available
- No duplicate supersession ADR pages are created across retry attempts

---

### Scenario 7: Complete Audit Trail Navigation

**Story Reference:** US-RD-007

> **Given** a pull request went through the full lifecycle: initial ADR published with violations → developer remediated → supersession ADR published
> **When** Taylor (Technical Auditor) navigates to the Confluence page for the original ADR
> **Then** the original ADR page contains a `superseded_by` reference with a direct link to the supersession ADR page, and the supersession ADR contains a `supersedes` reference linking back to the original.

**Verification:**
- Original ADR page is not deleted or altered in content — only the `superseded_by` field is added
- The `superseded_by` link resolves to the correct supersession ADR page
- The `supersedes` link on the supersession ADR resolves to the correct original ADR page
- An auditor can navigate the complete decision chain without accessing any system other than Confluence

---

## Success Criteria

### Completeness & Accuracy

| Metric | Target |
|---|---|
| Percentage of remediated PRs that receive a re-evaluation within the evaluation latency SLA after a push event | ≥ 95% |
| Accuracy of violation resolution detection — resolved practices correctly identified as `RESOLVED` | ≥ 98% |
| False resolution rate — practices incorrectly marked `RESOLVED` when the violation persists | ≤ 1% |
| New violations introduced during remediation that are correctly detected | ≥ 90% (consistent with base detection accuracy) |

### Audit Trail Integrity

| Metric | Target |
|---|---|
| Percentage of resolution events that produce a published supersession ADR in Confluence | 100% |
| Percentage of supersession ADRs that contain a valid `supersedes` back-reference | 100% |
| Percentage of original ADRs updated with a `superseded_by` reference upon supersession | 100% |
| Violation register entries that remain `OPEN` beyond 24 hours after confirmed resolution | 0 |

### Developer Experience

| Metric | Target |
|---|---|
| Time from remediation push event to developer notification of re-evaluation outcome | ≤ 15 minutes |
| Developer satisfaction score (survey) for remediation feedback clarity | ≥ 4/5 |
| Percentage of violation remediations completed before PR merge (vs. post-merge) — measured increase over baseline established at initial Agent Architect rollout | ≥ 30% improvement within 2 quarters |

### Governance & Compliance

| Metric | Target |
|---|---|
| Open violations in the register that have been remediated in the source artifact but not yet reflected as `RESOLVED` | 0 within the evaluation latency SLA |
| ADRs that pass enterprise audit review without requiring supplemental documentation to explain resolution history | ≥ 85% |
| Blocked ADRs correctly auto-published upon full Critical violation resolution (without requiring manual architect re-approval) | 100% |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-RD-01 | A "push event" on a pull request is a reliable and available signal from the GitLab integration — each new commit set pushed to a PR branch fires a distinct, detectable event | Without reliable push event signals, a polling mechanism would be required, increasing latency and resource consumption |
| A-RD-02 | The violation register maintains a persistent, queryable association between each violation entry and the source pull request or spec artifact identifier, enabling the Remediation Detector to determine which artifacts to monitor | If the register does not support this linkage, a new monitoring table or index would need to be established |
| A-RD-03 | A supersession ADR is the correct formal mechanism for recording resolution; the enterprise ADR template either already accommodates `supersedes` / `superseded_by` fields or can be extended to do so without a separate template approval process | If the template cannot be extended, resolution recording would require a different documentation approach, potentially requiring manual involvement |
| A-RD-04 | For a previously `BLOCKED` ADR (never published to Confluence), the supersession ADR upon full resolution is the first published record in Confluence — there is no original page to update with a `superseded_by` reference | If organizations require the blocked ADR to be published in its blocked state first, the publication workflow must be redesigned |
| A-RD-05 | Partial resolution (some but not all violations on a PR resolved) still warrants a supersession ADR publication, as the updated compliance state is materially different from the original and warrants a formal record | If the organization prefers to publish only upon full resolution, the trigger logic for supersession ADR generation must be restricted |
| A-RD-06 | The skills library version at the time of re-evaluation is the authoritative version for the re-evaluation, not a pinned version from the original evaluation, except when the major version has changed (which would require explicit architectural review of the version upgrade) | Pinning to original version across all re-evaluations would mean remediation could be assessed against outdated standards; always using latest could introduce new failures on unrelated practices |
| A-RD-07 | Developer notifications are delivered through the same notification channel configured for initial violation notifications (per A-09 in the PRD); no new notification channel is required | A different notification destination for remediation confirmations would require a new integration |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Automatic code or spec remediation suggestions** — The Remediation Detector identifies whether a violation has been resolved; it does not suggest how to fix it, generate corrected code, or propose alternative patterns.
2. **Retroactive re-evaluation of pre-existing open violations** — The Remediation Detector activates on push events for artifacts that carry open violations from the point of this feature's activation forward. It does not batch-reprocess violations that existed before activation.
3. **Scheduled or periodic re-evaluation without a push trigger** — Re-evaluation is event-driven (push events only). Time-based re-scanning of open violations is not in scope.
4. **Violation closure by architect without re-evaluation** — The manual override path (FR-025 of the PRD) is a separate workflow. This feature concerns only automated detection of remediation through re-evaluation.
5. **Multi-PR violation deduplication** — If the same architectural practice is violated in two separate PRs, each is tracked and resolved independently. Cross-PR violation aggregation or deduplication is not in scope.
6. **Supersession ADR content editing by users** — Supersession ADRs are generated by the agent from the re-evaluation output. User-initiated edits to supersession ADR content in Confluence are not mediated by this feature.
7. **SLA breach escalation for unresolved violations** — Tracking and escalating violations that remain unresolved beyond a time threshold is a reporting feature, not a remediation detection responsibility.
8. **Remediation detection for Claude Code session decisions** — This feature targets pull request and spec push events. Claude Code session decisions that are not surfaced through a PR or spec artifact revision are not monitored for remediation in this feature.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-RD-001 | When a PR has a mix of violation severities (e.g., one `CRITICAL` and one `MAJOR`) and only the `MAJOR` is resolved in a re-evaluation, should a supersession ADR be published for the partial resolution, or should supersession ADR publication be deferred until the `CRITICAL` violation is also resolved? Publishing a supersession ADR with a still-`BLOCKED` status may cause confusion about whether the block is lifted. **[NEEDS CLARIFICATION]** | Determines whether partial resolution on a blocked ADR produces a Confluence artifact or only an internal register update | Enterprise Architect |
| OQ-RD-002 | What is the expected behavior when a pull request is closed or merged while it still carries open violations — should the violation register entries remain `OPEN`, be automatically transitioned to `ACCEPTED_AS_DEBT` with a notification, or be escalated? This boundary condition defines the complete violation lifecycle and is directly upstream of the Remediation Detector's monitoring scope. **[NEEDS CLARIFICATION]** | Determines whether the Remediation Detector continues monitoring closed/merged PRs and whether a new violation status is required | Enterprise Architect + Engineering Manager |
| OQ-RD-003 | When a skills library version change occurs between the original evaluation and a re-evaluation (e.g., 2.1 → 2.2), and the re-evaluation introduces a new violation solely because the new library version added a new practice that the artifact does not satisfy, should this count as a "new violation introduced during remediation" or as a "library-driven compliance gap"? The distinction affects developer notification framing and violation register categorization. **[NEEDS CLARIFICATION]** | Determines whether library-version-driven violations are categorized and communicated differently from artifact-change-driven violations | Enterprise Architect + Technical Auditor |

---

## Quality Checklist

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] All requirements are testable and unambiguous
- [x] Success criteria are measurable and technology-agnostic
- [x] All mandatory sections completed
- [x] Maximum 3 [NEEDS CLARIFICATION] markers