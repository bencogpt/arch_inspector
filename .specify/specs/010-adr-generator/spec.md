# Feature Specification: ADR Generator

**Feature ID:** FEAT-ADR-GEN-001
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context and Problem Being Solved

When Agent Architect completes an architectural evaluation, the raw output is a structured compliance assessment — a list of practices evaluated, satisfied, and violated. That assessment has no value to an auditor, an architect, or a developer until it becomes a coherent, permanently-recorded document that conforms to the enterprise ADR standard.

The ADR Generator is the bridge between evaluation output and institutional record. It transforms a compliance assessment into a complete, publication-ready Architecture Decision Record by populating every required template section from the triggering artifact's content, assigning a globally unique and collision-free identifier, applying the correct lifecycle status based on the compliance outcome, and embedding structured Violation Notice sections or compliance confirmation statements as warranted.

Without this feature, every architectural evaluation is a transient in-memory event. With it, every evaluation becomes a durable, auditable record that satisfies regulatory traceability requirements, communicates violation details to responsible parties, and provides the Confluence Publisher with a self-contained, valid ADR payload ready for immediate publication.

### Why This Feature Matters Now

The ADR Generator is the central output mechanism of the entire Agent Architect system. Three upstream capabilities — Trigger Classification, Standards Evaluation, and Violation Detection — produce no externally visible value until the ADR Generator materializes their outputs into a record. It is also the primary compliance artifact: the organization's audit evidence, developer feedback vehicle, and architectural memory depend entirely on the completeness and correctness of what this feature produces.

Additionally, the enterprise ADR template is a ratified governance artifact. Inconsistent adherence to its structure — missing sections, unlabeled violations, absent compliance confirmations — undermines audit credibility. The ADR Generator enforces template conformance as a non-negotiable quality gate, ensuring that no ADR reaching Confluence is structurally incomplete.

---

## Functional Requirements

### Identifier Assignment

**FR-ADR-001** — The system shall assign a unique ADR identifier to every generated ADR. This identifier shall be collision-free across all projects, environments, and concurrent generation events connected to the same enterprise instance.

**FR-ADR-002** — The identifier scheme shall be sequential and human-readable, expressing project context and sequence number (e.g., `ADR-[PROJECT-CODE]-[SEQUENCE]`). The sequence shall never repeat or reuse a retired number within a project scope.

**FR-ADR-003** — Identifier assignment shall be atomic: if two high-impact events are detected simultaneously, each shall receive a distinct identifier with no gap, duplication, or collision.

**FR-ADR-004** — The identifier shall be permanently assigned at the moment of ADR generation and shall never change through any subsequent amendment, remediation, or status transition.

**FR-ADR-005** — When an ADR supersedes a prior ADR, the superseding ADR shall receive a new identifier; the prior identifier shall be preserved in both records as a cross-reference.

### Template Population

**FR-ADR-006** — Every generated ADR shall contain all mandatory sections of the enterprise ADR template: **Title**, **Status**, **Context**, **Decision**, **Consequences**, **Alternatives Considered**, **Related Decisions**, and **Skills Library Version**.

**FR-ADR-007** — Every mandatory section shall be populated with content derived directly from the triggering artifact — the spec text, PR description, or Claude Code decision context. No section shall be left empty or populated with placeholder text.

**FR-ADR-008** — The **Title** section shall be derived from the decision subject identified in the triggering artifact and shall uniquely describe the decision in plain language.

**FR-ADR-009** — The **Context** section shall include: (a) the trigger source type (Spec, PR, or Claude Code session), (b) a verbatim excerpt or direct link to the originating artifact, and (c) the business or technical driver for the decision as expressed in the triggering artifact.

**FR-ADR-010** — The **Decision** section shall state the specific architectural choice made, as extracted from the triggering artifact content, without agent interpretation or paraphrase beyond structural formatting.

**FR-ADR-011** — The **Consequences** section shall reflect the compliance assessment outcome: for compliant decisions, the expected benefits of the decision; for decisions with violations, the consequences shall additionally include the documented risk of each violation.

**FR-ADR-012** — The **Alternatives Considered** section shall be populated from content present in the triggering artifact. When the triggering artifact contains no documented alternatives, the section shall note this explicitly rather than being omitted or fabricated.

**FR-ADR-013** — The **Skills Library Version** field shall record the exact version of the enterprise best practices library against which the evaluation was performed.

**FR-ADR-014** — The **Related Decisions** section shall automatically include references to any previously-generated ADRs that share the same project scope and at least one common practice domain evaluated in the current ADR.

### Status Assignment

**FR-ADR-015** — Every ADR shall be assigned exactly one status value drawn from the defined state machine. The valid status values are: **Accepted**, **Accepted with Violations**, **Blocked**, and **Superseded**.

**FR-ADR-016** — Status **Accepted** shall be assigned when the compliance assessment finds zero violations across all evaluated practice domains.

**FR-ADR-017** — Status **Accepted with Violations** shall be assigned when the compliance assessment identifies one or more violations with severity **Major** or **Advisory** and zero violations with severity **Critical**.

**FR-ADR-018** — Status **Blocked** shall be assigned when the compliance assessment identifies one or more violations with severity **Critical**, regardless of whether additional Major or Advisory violations also exist.

**FR-ADR-019** — Status **Superseded** shall be assigned only when a subsequent ADR formally replaces the current ADR through the amendment process; the system shall never assign this status at initial generation time.

**FR-ADR-020** — The status assignment shall be deterministic: identical compliance assessment inputs shall always produce the same status assignment. No status shall require human input to assign at generation time.

**FR-ADR-021** — When an ADR's status transitions after initial generation (e.g., from **Blocked** to **Accepted with Violations** following an architect override, or from **Accepted with Violations** to **Accepted** following remediation), the status change shall be recorded as a dated entry in a **Status History** field within the ADR, preserving all prior states.

### Violation Notice Section

**FR-ADR-022** — When the compliance assessment identifies one or more violations of any severity, the ADR shall include a dedicated **Violation Notice** section positioned immediately after the **Consequences** section.

**FR-ADR-023** — The **Violation Notice** section shall contain one entry per detected violation. Each entry shall include all four required fields: (a) the violated practice name as it appears in the skills library, (b) the practice domain (API Design, Architecture Style, Data Modeling, DBMS Selection, or Search Engine Selection), (c) the violation severity (Critical, Major, or Advisory), and (d) a plain-language description of the specific deviation detected in the triggering artifact.

**FR-ADR-024** — The deviation description in each Violation Notice entry shall reference a specific element of the triggering artifact — a named field, a quoted excerpt, or a linked line reference — not a generic statement about the practice domain.

**FR-ADR-025** — When a violation is subsequently remediated and the ADR status transitions to **Accepted**, each Violation Notice entry shall be annotated inline with the label **[Remediated]**, the remediation timestamp, and a reference to the artifact that resolved the violation. The original violation entry text shall remain visible and unmodified.

**FR-ADR-026** — When an architect override is recorded for a **Critical** violation, the corresponding Violation Notice entry shall be annotated with: the override authority (role and identity), the override timestamp, and the verbatim justification text submitted by the overriding architect.

**FR-ADR-027** — An ADR with status **Accepted** shall never contain an un-annotated Violation Notice entry. The presence of an unannotated Violation Notice entry in an **Accepted** ADR is a structural integrity error that prevents publication.

### Compliance Confirmation Statement

**FR-ADR-028** — When the compliance assessment identifies zero violations, the ADR shall include a **Compliance Confirmation** section positioned immediately after the **Consequences** section in place of a Violation Notice section.

**FR-ADR-029** — The **Compliance Confirmation** section shall explicitly list each practice domain evaluated, confirm that the decision satisfied each evaluated practice, and state the skills library version used for evaluation.

**FR-ADR-030** — The **Compliance Confirmation** section shall not appear in any ADR that contains a **Violation Notice** section. An ADR may contain one or the other, never both.

**FR-ADR-031** — Practice domains that were evaluated and found not applicable to the triggering decision shall be listed in the **Compliance Confirmation** section under a distinct sub-heading **Not Applicable**, with a one-sentence explanation of why the domain was not relevant.

### Structural Integrity and Validation

**FR-ADR-032** — Before an ADR is released to the Confluence Publisher, it shall pass a structural validation check that verifies: (a) all mandatory sections are present and non-empty, (b) the identifier is unique and correctly formatted, (c) the status value is from the defined state machine, (d) either a Violation Notice or a Compliance Confirmation section is present but not both, and (e) the skills library version field is populated.

**FR-ADR-033** — An ADR that fails structural validation shall not be released to the Confluence Publisher. The failure shall be logged with the specific validation rule(s) violated, and the triggering event's responsible owner shall be notified.

**FR-ADR-034** — The structural validation rules shall be independently testable against a corpus of sample ADR payloads without invoking the evaluation engine or Confluence.

**FR-ADR-035** — Every generated ADR shall record the generation timestamp (the moment the ADR was produced), which is distinct from and preserved separately from the publication timestamp recorded by the Confluence Publisher.

### Source Citation Integrity

**FR-ADR-036** — Every claim made in the ADR about the triggering decision shall include a traceable source citation — either a verbatim quote from the triggering artifact, a direct link to the artifact, or both. The ADR shall never contain agent-inferred content presented as fact without an accompanying citation.

**FR-ADR-037** — When the triggering artifact does not contain sufficient content to populate a mandatory ADR section, the section shall explicitly state that the source artifact lacked this information, rather than generating inferred or fabricated content. This condition shall be flagged as a structural warning to the responsible owner.

---

## User Stories

### Primary Flows

**US-ADR-001** *(P1)*
As **Taylor (Technical Auditor)**, I want every high-impact decision to produce an ADR that contains all mandatory template sections populated from the real decision context so that I can present a complete and traceable audit trail without supplementing the record manually.

**US-ADR-002** *(P1)*
As **Jordan (Senior Developer)**, I want the ADR generated from my spec or PR to accurately reflect what I actually wrote — not a paraphrase or inference — so that I can trust the record represents my intent and I am not held accountable for content I did not author.

**US-ADR-003** *(P1)*
As **Alex (Enterprise Architect)**, I want every ADR to display the exact skills library version used during evaluation so that I can determine whether a historical ADR was evaluated against an outdated standard and schedule re-evaluation if practices have changed materially.

**US-ADR-004** *(P1)*
As **Taylor (Technical Auditor)**, I want ADRs that contain violations to present each violation in a structured, consistent format — with practice name, domain, severity, and deviation description — so that I can identify the nature and scope of non-compliance without reading unstructured narrative.

**US-ADR-005** *(P1)*
As **Alex (Enterprise Architect)**, I want the ADR status to be assigned automatically and deterministically from the compliance outcome — Accepted, Accepted with Violations, or Blocked — so that status values are trustworthy and cannot be set to a misleading value by any party without a formal recorded state transition.

**US-ADR-006** *(P1)*
As **Jordan (Senior Developer)**, I want compliant decisions to receive an explicit Compliance Confirmation statement that names the evaluated practices so that my team has documented evidence of due diligence, not merely the absence of a violation notice.

### Error Paths and Edge Cases

**US-ADR-007** *(P2)*
As **Alex (Enterprise Architect)**, I want ADRs for remediated violations to retain the original violation entry with a clear **[Remediated]** annotation rather than removing the violation text, so that the historical record shows what was wrong and when it was fixed — not just the current clean state.

**US-ADR-008** *(P2)*
As **Alex (Enterprise Architect)**, I want Critical violation overrides to be recorded permanently within the Violation Notice entry — naming the overriding authority, the timestamp, and the verbatim justification — so that exception decisions are as traceable as violations themselves.

**US-ADR-009** *(P2)*
As **Taylor (Technical Auditor)**, I want ADRs generated concurrently for multiple high-impact events to each receive a unique, collision-free identifier so that the audit record has no gaps, duplicates, or ambiguous entries even during high-velocity development periods.

**US-ADR-010** *(P2)*
As **Jordan (Senior Developer)**, I want to be notified when my triggering artifact lacks sufficient content to populate a mandatory ADR section so that I understand why my spec or PR produced an incomplete ADR and know what to add to resolve it.

**US-ADR-011** *(P3)*
As **Alex (Enterprise Architect)**, I want the ADR's **Related Decisions** section to automatically surface previously-generated ADRs in the same domain so that I can evaluate consistency across decisions without manually searching Confluence.

**US-ADR-012** *(P3)*
As **Sam (Engineering Manager)**, I want the ADR's **Status History** to preserve every prior status with a timestamp so that I can reconstruct the lifecycle of a decision — when it was blocked, when it was overridden, and when it was remediated — without relying on Confluence page revision history.

---

## User Scenarios and Acceptance Criteria

### Scenario 1: Compliant Decision Produces a Complete, Accepted ADR

**Story Reference:** US-ADR-001, US-ADR-003, US-ADR-006

> **Given** an architectural evaluation completes with zero violations for a spec that defines a new microservice selecting a DBMS from the approved enterprise catalog
> **When** the ADR Generator processes the compliance assessment
> **Then** the ADR Generator produces a complete ADR with all mandatory sections populated from the spec content, assigns it a unique sequential identifier, sets status to **Accepted**, includes a **Compliance Confirmation** section listing all evaluated practice domains and the skills library version, contains no Violation Notice section, and releases the ADR to the Confluence Publisher.

**Verification:**
- All mandatory template sections (Title, Status, Context, Decision, Consequences, Alternatives Considered, Related Decisions, Skills Library Version) are present and non-empty
- Status is **Accepted**
- Compliance Confirmation section is present and names each evaluated practice domain
- No Violation Notice section is present
- ADR identifier follows the defined scheme and does not duplicate any existing ADR identifier
- Skills library version field is populated
- Generation timestamp is recorded

---

### Scenario 2: Major Violation Produces a Correctly Structured Violation Notice

**Story Reference:** US-ADR-001, US-ADR-004, US-ADR-005

> **Given** an architectural evaluation detects a single Major violation — a PR that introduces synchronous service coupling in violation of the enterprise event-driven architecture standard
> **When** the ADR Generator processes the compliance assessment
> **Then** the ADR Generator assigns status **Accepted with Violations**, generates a **Violation Notice** section containing one entry with all four required fields populated from the evaluation output, positions the Violation Notice immediately after the Consequences section, and releases the ADR to the Confluence Publisher without requiring human action.

**Verification:**
- ADR status is **Accepted with Violations**
- Violation Notice section is present and positioned after Consequences
- Violation entry contains: (a) practice name matching the skills library entry, (b) domain "Architecture Style," (c) severity "Major," (d) deviation description that references a specific element of the PR content
- Compliance Confirmation section is absent
- Structural validation passes; ADR is released to the Confluence Publisher

---

### Scenario 3: Critical Violation Produces a Blocked ADR

**Story Reference:** US-ADR-004, US-ADR-005, US-ADR-008

> **Given** an architectural evaluation detects a Critical violation — a spec defining PII storage in a non-approved DBMS configuration
> **When** the ADR Generator processes the compliance assessment
> **Then** the ADR Generator assigns status **Blocked**, generates a complete ADR including a Violation Notice entry with severity **Critical**, and releases the ADR payload to the Confluence Publisher with a **Blocked** flag that prevents publication until an override or remediation is recorded.

**Verification:**
- ADR status is **Blocked**
- Violation Notice entry severity is **Critical**
- Structural validation passes; ADR payload is generated
- ADR is withheld from Confluence publication (Confluence Publisher receives the **Blocked** flag and does not publish)
- Generation timestamp is recorded independently of any future publication timestamp

> **Given** Alex submits an override for the blocked ADR with a written justification
> **When** the override is recorded in the system
> **Then** the Violation Notice entry for the Critical violation is annotated with Alex's identity, the override timestamp, and the verbatim justification text; the ADR status transitions to **Accepted with Violations**; the status transition is recorded in the Status History field; and the ADR is released to the Confluence Publisher.

**Verification:**
- Violation Notice entry contains override authority, timestamp, and verbatim justification
- ADR status is now **Accepted with Violations**
- Status History records the transition from **Blocked** to **Accepted with Violations** with timestamp
- Original Critical violation entry text is intact and unmodified

---

### Scenario 4: Violation Remediation Annotates the Existing ADR

**Story Reference:** US-ADR-007, US-ADR-012

> **Given** an ADR exists with status **Accepted with Violations** containing a Violation Notice entry for a Major API design violation
> **When** the developer revises the triggering artifact to comply with the violated practice and the agent re-evaluates the artifact with a clean compliance result
> **Then** the ADR Generator produces an updated ADR payload in which the Violation Notice entry is annotated **[Remediated]** with the remediation timestamp and a reference to the resolving artifact; the ADR status transitions to **Accepted**; the status transition is recorded in the Status History; and no new ADR identifier is assigned.

**Verification:**
- Violation Notice entry is annotated **[Remediated]** with timestamp and resolving artifact reference
- Original violation text is preserved and unmodified beneath the annotation
- ADR status is **Accepted**
- Compliance Confirmation section is now present
- Status History records the transition from **Accepted with Violations** to **Accepted**
- ADR identifier is unchanged from the original; no duplicate ADR is created

---

### Scenario 5: Concurrent High-Impact Events Receive Collision-Free Identifiers

**Story Reference:** US-ADR-009

> **Given** three high-impact trigger events are detected and submitted to the ADR Generator within the same five-second window, across two different projects in the same enterprise instance
> **When** the ADR Generator processes all three events
> **Then** each ADR is assigned a distinct, correctly-formatted identifier; no two identifiers are the same; no identifier is skipped or repeated; and all three ADRs pass structural validation.

**Verification:**
- Three distinct ADR identifiers are assigned
- All three identifiers conform to the defined scheme
- No identifier value is shared between the three ADRs
- Each ADR passes structural validation independently

---

### Scenario 6: Insufficient Source Artifact Content Triggers a Structural Warning

**Story Reference:** US-ADR-010, FR-ADR-037

> **Given** a triggering spec artifact contains a DBMS selection decision but no documentation of alternatives considered
> **When** the ADR Generator populates the **Alternatives Considered** section
> **Then** the section explicitly states that the source artifact contained no documentation of alternatives; a structural warning is generated and delivered to the spec author; and the ADR is not blocked from publication solely on the basis of this gap — it is released to the Confluence Publisher with the warning annotation visible in the section.

**Verification:**
- **Alternatives Considered** section is present and contains the explicit gap statement (not empty, not omitted)
- A structural warning notification is delivered to the triggering artifact's responsible owner
- ADR is released to Confluence Publisher (publication is not blocked by this condition alone)
- The gap statement does not constitute a fabricated or inferred claim

---

### Scenario 7: ADR with Multiple Violations Across Domains

**Story Reference:** US-ADR-001, US-ADR-004, FR-ADR-022, FR-ADR-023

> **Given** an architectural evaluation detects three violations: one Critical (DBMS Selection), one Major (API Design), and one Advisory (Architecture Style)
> **When** the ADR Generator processes the compliance assessment
> **Then** the ADR status is **Blocked** (Critical violation present), the Violation Notice section contains three entries — one per violation — each with all four required fields accurately populated, and the entries are ordered by severity descending (Critical first, then Major, then Advisory).

**Verification:**
- ADR status is **Blocked**
- Violation Notice section contains exactly three entries
- Each entry contains all four required fields specific to that violation
- Entries are ordered Critical → Major → Advisory
- No Compliance Confirmation section is present

---

## Success Criteria

### Completeness

| Metric | Target |
|---|---|
| Percentage of generated ADRs that pass structural validation on first generation attempt | ≥ 98% |
| Percentage of generated ADRs in which every mandatory section is populated with source-derived content | 100% |
| Percentage of Violation Notice entries that contain all four required fields | 100% |
| Percentage of compliant ADRs that include a Compliance Confirmation section | 100% |

### Identifier Integrity

| Metric | Target |
|---|---|
| Identifier collision rate across any volume of concurrent generation events | 0 collisions |
| Percentage of identifiers that conform to the defined scheme | 100% |
| Number of reused or recycled identifiers across the full enterprise instance lifetime | 0 |

### Status Accuracy

| Metric | Target |
|---|---|
| Percentage of status assignments matching the expected outcome for a defined test corpus of compliance assessments | 100% |
| Number of ADRs where status was set to a value outside the defined state machine | 0 |
| Percentage of status transitions recorded in the Status History field with a timestamp | 100% |

### Source Fidelity

| Metric | Target |
|---|---|
| Percentage of ADR claims traceable to a verbatim source citation or direct artifact link | 100% |
| Number of ADRs published to Confluence containing fabricated or inferred content presented as fact | 0 |

### Developer and Auditor Experience

| Metric | Target |
|---|---|
| Time from evaluation completion to a structurally-valid ADR payload ready for publication | ≤ 30 seconds |
| Percentage of generated ADRs that pass enterprise audit review without requiring manual supplementation of template sections | ≥ 85% |
| Developer satisfaction score on accuracy of ADR content reflecting their actual decision | ≥ 4/5 |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-ADR-01 | The enterprise ADR template is a ratified, stable artifact with defined mandatory sections. This feature adopts the template; it does not define it. The mandatory sections listed (Title, Status, Context, Decision, Consequences, Alternatives Considered, Related Decisions, Skills Library Version) are assumed to be the complete and approved set. | If the template changes post-launch, all generated ADRs prior to the change will reflect the prior template version; a migration decision will be required. |
| A-ADR-02 | The identifier scheme (`ADR-[PROJECT-CODE]-[SEQUENCE]`) is sufficient for enterprise uniqueness. Project codes are assumed to be pre-registered, stable, and unique across the enterprise instance. | If project codes are not maintained or are duplicated, identifier uniqueness cannot be guaranteed without additional scope in the identifier scheme. |
| A-ADR-03 | Violation entries within a single ADR are ordered by severity descending (Critical → Major → Advisory). This ordering is assumed to be the preferred presentation for audit and review purposes. | If a different ordering preference exists (e.g., by domain, by detection order), the ordering logic requires reconfiguration. |
| A-ADR-04 | The **Alternatives Considered** section is populated solely from content present in the triggering artifact. The agent is not expected to research or suggest alternatives independently. | If stakeholders expect the agent to propose alternatives for decisions where none were documented, this becomes a scope expansion requiring integration with the evaluation engine's recommendation capability. |
| A-ADR-05 | A single ADR is generated per trigger event. If a trigger event encompasses multiple distinct architectural decisions (e.g., a PR that selects both a DBMS and a search engine), all decisions are captured within one ADR with multiple compliance assessment sections, not split into multiple ADRs. | If per-decision granularity is required, the identifier scheme and publication model require revision. |
| A-ADR-06 | "Related Decisions" auto-linking is scoped to ADRs within the same project and sharing at least one practice domain. Cross-project related decision linking is a future capability. | Teams with cross-project architectural dependencies will need to add cross-project links manually in the initial version. |

---

## Out of Scope

The following are explicitly outside the boundaries of this feature:

1. **Template definition or modification** — This feature populates an existing approved enterprise ADR template. Changing template structure, adding new sections, or retiring existing sections is a governance process outside this feature's authority.
2. **Confluence page formatting and rendering** — The ADR Generator produces a structured content payload. How that payload is visually rendered in Confluence (page layout, macros, table formatting) is the responsibility of the Confluence Publisher feature.
3. **Violation detection logic** — This feature consumes a completed compliance assessment. The determination of whether a violation exists, its severity assignment, and its practice domain classification are the responsibility of the Standards Evaluation feature.
4. **Trigger classification** — This feature activates after a trigger event has been classified as high-impact. The logic for classifying events as high-impact or routine is the responsibility of the Trigger Classifier feature.
5. **Override authorization and workflow** — This feature records override data provided to it. The workflow for an architect to submit, authenticate, and approve an override is the responsibility of the Violation Management feature.
6. **Notification delivery** — When structural warnings or status transitions occur, this feature emits notification events. The delivery of those notifications to stakeholders via their communication platform is the responsibility of the Notification feature.
7. **Historical ADR backfill** — Generating ADRs for decisions made prior to Agent Architect activation is explicitly excluded per the PRD out-of-scope declaration.
8. **Per-project ADR template variants** — All projects share one enterprise ADR template in v1. Per-project template customization is a future capability.
9. **ADR search and querying** — Locating ADRs by attribute (domain, project, date, status) is a Confluence responsibility via its native search capability; this feature does not build a separate ADR index or query interface.
10. **Automatic remediation suggestion** — The ADR records what was violated. The agent does not generate recommended fixes, refactored specs, or corrected code in the ADR content.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-ADR-001 | When a PR contains multiple distinct architectural decisions spanning different practice domains — for example, a simultaneous DBMS selection and a new API contract definition — should the ADR Generator produce one ADR covering all decisions with multiple Compliance Confirmation or Violation Notice entries, or one ADR per discrete decision? The single-ADR approach is assumed (see A-ADR-05), but multi-ADR production would significantly alter the identifier scheme, status assignment logic (a PR could produce one Accepted and one Blocked ADR simultaneously), and Confluence page organization. | **[NEEDS CLARIFICATION]** Determines identifier volume, status model complexity, and Confluence hierarchy design | Enterprise Architect + Technical Auditor |
| OQ-ADR-002 | The **Related Decisions** section is specified to auto-link ADRs sharing the same project and at least one common practice domain. What is the maximum lookback window for this auto-linking — all historical ADRs in the project, or only those generated within a configurable recency window (e.g., the last 90 days)? Without a bound, this query grows unbounded over time and may surface low-relevance links that reduce signal quality for auditors. | **[NEEDS CLARIFICATION]** Affects Related Decisions section utility and the computational scope of the lookback query at generation time | Enterprise Architect + Technical Auditor |
| OQ-ADR-003 | When a triggering artifact (spec or PR description) is written in a language other than English, should the ADR Generator produce the ADR in that language, in English only, or in both? The enterprise operates in a multilingual environment but the ADR template and skills library are English-only. This affects the validity of verbatim source citations (which would be in the source language) alongside English template sections. | **[NEEDS CLARIFICATION]** Affects source citation fidelity requirement (FR-ADR-036), template section language policy, and audit readability standards | Enterprise Architect + Technical Auditor |

---

*Specification prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented and subject to revision upon stakeholder review. Open questions must be resolved before transition to the Stories and Tasks phase.*