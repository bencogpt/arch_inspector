# Feature Specification: Compliance Evaluation Engine

**Feature ID:** FEAT-CEE-001
**Parent:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect detects high-impact architectural decisions from three trigger sources — SDD specs, GitLab PRs, and Claude Code sessions — but detection alone produces no value. The missing capability is the analytical core: a dedicated function that takes a decision artifact and produces a structured, authoritative verdict on whether that decision conforms to each relevant enterprise best practice.

Without this engine, the downstream ADR generator has no facts to record, the violation handler has nothing to act on, and the audit trail is empty. Every other Agent Architect capability depends on this component's output.

### Why This Feature Matters Now

Two specific conditions make the Compliance Evaluation Engine the highest-priority feature to specify:

1. **It is the dependency blocker for the entire system.** ADR generation, Confluence publication, violation routing, and stakeholder notification are all downstream of a compliance verdict. Nothing ships until this feature is defined.

2. **Its correctness requirements are unusually strict.** Unlike many analytical features where approximations are acceptable, enterprise architectural governance demands reproducibility and auditability. The same decision evaluated twice must produce the same result. Evaluations must cite only what is present in the source artifact — never infer, hallucinate, or assume context. This constrains the feature's behavior in ways that must be captured in requirements before any technical work begins.

The engine defines the contract between the agent's detection layer and its documentation layer. Getting that contract right is the foundational act of this project.

---

## Functional Requirements

### Evaluation Scope

**FR-CEE-001** — The engine shall accept a single decision artifact as input per evaluation run. The artifact must originate from one of the three defined trigger sources: an SDD spec document, a GitLab pull request payload, or a Claude Code session decision record.

**FR-CEE-002** — The engine shall evaluate the input artifact against every practice domain relevant to the decision type detected in the artifact. Relevance determination shall be rule-based and driven by the enterprise best practices library, not inferred by the engine.

**FR-CEE-003** — The engine shall produce one compliance outcome record per evaluated practice. A practice not applicable to the decision type shall produce an "Not Applicable" outcome, not an absence of record.

**FR-CEE-004** — The engine shall produce exactly four outcome classifications per practice: **Compliant**, **Violation — Critical**, **Violation — Major**, **Violation — Minor**, or **Not Applicable**. No other outcome states are permitted.

**FR-CEE-005** — The engine shall produce a complete, structured compliance assessment as its output containing: the evaluation identifier, the trigger source reference, the skills library version used, the evaluation timestamp, and the full set of per-practice outcome records.

### Compliance Determination

**FR-CEE-006** — For each evaluated practice, the engine shall determine compliance by comparing observable characteristics of the decision artifact against the criteria defined in the enterprise best practices library for that practice. The criteria in the library are the sole reference; no external context, prior evaluations, or general knowledge may substitute.

**FR-CEE-007** — When a violation is identified, the engine shall assign a severity level consistent with the severity classification defined for that practice in the enterprise best practices library. The engine shall not independently reclassify a severity level defined by the library.

**FR-CEE-008** — For every violation finding, the engine shall produce a deviation description that states the specific characteristic of the decision artifact that conflicts with the practice criteria. The description shall be factual, specific, and free of speculation.

**FR-CEE-009** — For every violation finding, the engine shall include a verbatim citation: a direct, unmodified excerpt from the decision artifact that provides the evidence for the violation. If no verbatim excerpt can be produced from the artifact, the engine shall record the finding as "Unable to Cite — Insufficient Source Material" and classify it as **Advisory** pending human review, regardless of the library-defined severity.

**FR-CEE-010** — For every compliant finding, the engine shall include a verbatim citation from the decision artifact that supports the compliance determination. Compliance shall not be assumed from the absence of a violation.

**FR-CEE-011** — The engine shall not produce a violation finding based on information outside the provided decision artifact. Contextual assumptions, team history, prior decisions, and general architectural opinions are prohibited as evidence.

### Consistency & Reproducibility

**FR-CEE-012** — Given identical input — the same decision artifact evaluated against the same version of the enterprise best practices library — the engine shall always produce an identical compliance assessment. Evaluation outcomes shall be deterministic.

**FR-CEE-013** — Each evaluation run shall record which version of the enterprise best practices library was active at evaluation time. This version reference shall be immutably attached to the compliance assessment and carried into the generated ADR.

**FR-CEE-014** — The engine shall complete one evaluation run as a fully self-contained operation. No state from a prior evaluation shall influence the outcome of a subsequent evaluation.

### Output Structure

**FR-CEE-015** — The compliance assessment output shall conform to a defined, versioned schema. Any output that does not conform to the current schema version shall be rejected before it reaches the ADR generator, and the evaluation shall be flagged as failed.

**FR-CEE-016** — The compliance assessment shall include a top-level summary field that aggregates the highest-severity violation found across all practices, or confirms full compliance if no violations were found. This summary is the primary signal consumed by downstream violation routing.

**FR-CEE-017** — The compliance assessment output shall be structured to permit downstream consumers (ADR generator, violation handler, audit logger) to extract any individual practice outcome without parsing the full assessment.

### Failure & Boundary Handling

**FR-CEE-018** — If the engine cannot complete an evaluation due to malformed, unreadable, or empty input, it shall produce a structured failure record — not a partial compliance assessment. The failure record shall identify the nature of the input problem and block ADR generation until the input is resolved or manually overridden.

**FR-CEE-019** — If the enterprise best practices library is unavailable or fails schema validation at evaluation time, the engine shall halt the evaluation, record an "Evaluation Blocked — Library Unavailable" event, and notify the responsible architect. It shall not evaluate against a cached or fallback library version unless a fallback is explicitly approved in configuration.

**FR-CEE-020** — The engine shall enforce a maximum evaluation scope limit per run: if the number of practices applicable to a single decision exceeds the configured maximum, the engine shall evaluate the highest-priority practices first (priority defined in the skills library), complete as many as possible within the limit, and annotate the assessment to indicate which practices were not evaluated and why.

**FR-CEE-021** — The engine shall enforce a maximum input artifact size. Artifacts exceeding the defined size limit shall trigger a truncation notice in the compliance assessment; the evaluation shall proceed on the available content, and the truncation shall be recorded as a material limitation in the assessment.

---

## User Stories

### Epic: Accurate, Evidence-Based Compliance Assessment

**US-CEE-001** *(P1)*
As **Alex (Enterprise Architect)**, I want every high-impact architectural decision evaluated against all relevant enterprise practices so that I can be confident no applicable standard is accidentally skipped during automated review.

**US-CEE-002** *(P1)*
As **Taylor (Technical Auditor)**, I want every compliance finding — both violations and confirmations — to include a verbatim citation from the source artifact so that I can verify the engine's conclusions against the original evidence during an audit, without needing to re-run the evaluation.

**US-CEE-003** *(P1)*
As **Jordan (Senior Developer)**, I want violation findings to describe specifically what in my decision artifact conflicts with the practice criteria so that I know exactly what to change, not just that something is wrong.

**US-CEE-004** *(P1)*
As **Taylor (Technical Auditor)**, I want the same decision evaluated twice against the same library version to always produce the same result so that audit findings are stable and reproducible, not subject to randomness.

**US-CEE-005** *(P2)*
As **Alex (Enterprise Architect)**, I want each evaluation to record which version of the enterprise best practices library was used so that I can determine whether a past ADR was evaluated against current or superseded standards.

**US-CEE-006** *(P2)*
As **Jordan (Senior Developer)**, I want the engine to tell me when a practice is not applicable to my decision type so that I understand the full scope of what was and was not evaluated, rather than assuming unchecked practices were implicitly passed.

**US-CEE-007** *(P2)*
As **Alex (Enterprise Architect)**, I want the engine to produce a structured failure record when it cannot evaluate an artifact, rather than silently skipping or producing a misleading partial result, so that I can investigate and resolve input problems rather than receiving false confidence from an incomplete evaluation.

**US-CEE-008** *(P3)*
As **Sam (Engineering Manager)**, I want the engine to complete evaluation within a timeframe that does not hold up the developer's review cycle so that architectural governance adds oversight without adding friction to the development workflow.

**US-CEE-009** *(P3)*
As **Alex (Enterprise Architect)**, I want the engine to surface when a violation cannot be evidenced by a direct citation from the artifact so that findings requiring human judgment are distinguished from findings backed by clear evidence.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Fully Compliant Decision Produces Confirmed Compliance Assessment

**Story Reference:** US-CEE-001, US-CEE-002, US-CEE-004

> **Given** a high-impact SDD spec artifact that defines a new microservice with a DBMS selection that fully satisfies all applicable enterprise practice criteria in the current library version
> **When** the engine evaluates the artifact
> **Then** the engine produces a compliance assessment where every applicable practice records outcome "Compliant," each compliant finding includes a verbatim citation from the spec, the assessment top-level summary states full compliance, and the skills library version is recorded on the assessment.

**Verification:**
- Zero violation records present in the assessment
- Every "Compliant" finding contains a non-empty verbatim citation drawn directly from the spec text
- Assessment top-level summary field value is "Compliant"
- `skills-library-version` field is populated on the assessment
- Running the identical evaluation a second time produces an assessment identical in all finding fields

---

### Scenario 2: Decision With Multiple Violations Produces Correctly Classified Assessment

**Story Reference:** US-CEE-001, US-CEE-003, US-CEE-005

> **Given** a high-impact GitLab PR artifact that introduces a synchronous coupling pattern violating the event-driven architecture practice (severity: Major per library) and uses a non-approved DBMS for a write-heavy workload violating the DBMS selection practice (severity: Critical per library)
> **When** the engine evaluates the artifact
> **Then** the engine produces an assessment with two violation records: one classified Critical, one classified Major, each with a deviation description and verbatim citation; the assessment top-level summary reflects the highest severity found (Critical); and the ADR generator downstream receives a signal to route for Critical violation handling.

**Verification:**
- Exactly two violation records present, one Critical and one Major
- Each violation record contains: practice name, domain, severity, deviation description, verbatim citation
- Assessment top-level summary field value is "Violation — Critical"
- Downstream violation handler receives the Critical routing signal
- Severity classifications match those defined in the library for these practices (engine did not reclassify)

---

### Scenario 3: Practice Not Applicable to Decision Type Is Recorded as Not Applicable

**Story Reference:** US-CEE-006

> **Given** a Claude Code session decision record that documents an API contract definition decision with no DBMS selection component
> **When** the engine evaluates the artifact
> **Then** the DBMS Selection and Search Engine Selection practice domains each produce an outcome record classified "Not Applicable," API Design and Architecture Style domains produce outcomes (Compliant or Violation), and no practice domain is absent from the assessment.

**Verification:**
- Assessment contains outcome records for all practice domains defined in the library
- DBMS Selection and Search Engine Selection records carry outcome value "Not Applicable"
- No practice domain record is missing from the assessment
- "Not Applicable" records do not carry violation severity, citation, or deviation description fields

---

### Scenario 4: Identical Input Produces Identical Output on Repeated Evaluation

**Story Reference:** US-CEE-004

> **Given** a decision artifact previously evaluated by the engine, with the enterprise best practices library version unchanged
> **When** the same artifact is submitted for evaluation a second time
> **Then** the resulting compliance assessment is identical to the first in all finding fields: outcome classifications, severity levels, deviation descriptions, and verbatim citations.

**Verification:**
- All per-practice outcome fields match between run 1 and run 2
- Top-level summary matches between runs
- Skills library version recorded on both assessments is identical
- No finding present in run 1 is absent in run 2 and vice versa

---

### Scenario 5: Violation Without Citable Evidence Is Flagged as Advisory Pending Human Review

**Story Reference:** US-CEE-009

> **Given** a decision artifact where the engine's practice evaluation produces a potential violation finding but no verbatim excerpt from the artifact can be identified to support the finding
> **When** the engine records the finding
> **Then** the finding is recorded with outcome "Advisory — Insufficient Citation," the library-defined severity is overridden to Advisory pending human review, a notation explains that no supporting excerpt was locatable in the artifact, and the assessment does not classify the finding as a confirmed Violation.

**Verification:**
- Finding is present in the assessment with outcome "Advisory — Insufficient Citation"
- Severity field on this finding reflects "Advisory," not the library-defined severity
- Notation field explains the citation absence
- Finding is not counted toward the top-level summary's highest-confirmed severity
- Assessment is flagged for human architect review before ADR is finalized

---

### Scenario 6: Malformed Artifact Produces Structured Failure Record, Not a Partial Assessment

**Story Reference:** US-CEE-007

> **Given** a trigger event delivers an artifact payload that is empty or structurally invalid (e.g., a spec file that failed to parse, a PR payload missing required fields)
> **When** the engine attempts to initiate evaluation
> **Then** the engine produces a structured failure record identifying the nature of the input problem, no compliance assessment is generated (partial or otherwise), ADR generation is blocked, and the responsible architect is notified of the blocked evaluation.

**Verification:**
- No compliance assessment record exists for this evaluation attempt
- A structured failure record exists in the activity log with: evaluation attempt ID, trigger source reference, failure reason
- ADR generator receives a block signal, not an empty assessment
- Architect receives notification of the blocked evaluation within the configured alert window
- The event appears in the agent's activity log as "Evaluation Failed — Input Invalid"

---

### Scenario 7: Skills Library Unavailable Halts Evaluation and Alerts Architect

**Story Reference:** US-CEE-007, FR-CEE-019

> **Given** a high-impact trigger arrives and the engine attempts to load the enterprise best practices library, but the library fails schema validation
> **When** the engine detects the library problem
> **Then** evaluation halts immediately, a "Evaluation Blocked — Library Unavailable" event is logged, the responsible architect is notified, and no fallback or cached library is used unless a fallback is explicitly configured.

**Verification:**
- No compliance assessment is produced
- Event log contains "Evaluation Blocked — Library Unavailable" with timestamp and library version that failed
- Architect notification is delivered within the configured alert window
- If no fallback is configured, evaluation remains blocked until library is restored and valid
- If a fallback is explicitly configured, fallback library version is used and recorded on the eventual assessment

---

## Success Criteria

### Accuracy

| Metric | Target | Rationale |
|---|---|---|
| Violation detection rate against a validated test set of known-violation artifacts | ≥ 90% correct identification | Matches PRD quality target; below this, architects cannot trust the engine |
| False positive rate (compliant decisions flagged as violations) | ≤ 5% | Excessive false positives destroy developer trust and create noise that obscures real violations |
| Citation accuracy (verbatim citations verifiably present in source artifact) | 100% — zero fabricated citations | Constitutional Principle 1: evidence only; any fabricated citation is a critical failure |
| Severity accuracy (violation severity matches library-defined severity for practice) | 100% within library-defined practices | Engine must not override or reinterpret library-defined severity |

### Reproducibility

| Metric | Target |
|---|---|
| Identical assessments produced for identical inputs against identical library version | 100% of test cases |
| Variance in finding count between repeated evaluations of the same artifact | Zero variance permitted |

### Completeness

| Metric | Target |
|---|---|
| Practices evaluated per assessment vs. practices applicable per library (coverage rate) | 100% of applicable practices evaluated, or explicitly marked Not Applicable |
| Assessments that reach the ADR generator with all required schema fields populated | ≥ 99% |

### Timeliness

| Metric | Target |
|---|---|
| Time from trigger ingestion to completed compliance assessment available to ADR generator | Within the evaluation window that does not delay a typical synchronous code review cycle [NEEDS CLARIFICATION — see OQ-CEE-001] |

### Failure Handling

| Metric | Target |
|---|---|
| Malformed artifact evaluations that produce a structured failure record (vs. silent failure or partial assessment) | 100% |
| Architect notifications delivered when evaluation is blocked | 100% within the configured alert window |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-CEE-01 | The enterprise best practices library is already structured such that each practice has an explicitly defined severity level, applicable decision types, and evaluable criteria — the engine reads these values, it does not infer them | If the library lacks structured criteria, the engine cannot evaluate deterministically; library structuring becomes a prerequisite workstream |
| A-CEE-02 | Each practice in the library specifies which trigger source types it applies to (spec, PR, Claude Code session), enabling the engine to determine relevance without content heuristics | Without source-type applicability in the library, the engine must evaluate all practices against all decision types, increasing evaluation scope and noise |
| A-CEE-03 | A single evaluation run covers one decision artifact; the engine is not asked to compare two artifacts against each other or evaluate drift over time | If cross-artifact comparison is required, the stateless per-evaluation model needs significant rethinking |
| A-CEE-04 | The maximum number of practices applicable to any single decision type is bounded at a scale that can be evaluated within the latency window; the evaluation scope limit (FR-CEE-020) is a safety valve, not a routinely-triggered constraint | If most evaluations exceed the scope limit, prioritization logic becomes a critical design concern |
| A-CEE-05 | Verbatim citations are extractable as text from all three trigger source artifact formats; non-text artifacts (binary files, images) are not submitted as decision context | If non-text artifacts become decision inputs, citation capability must be scoped to text-extractable portions only |
| A-CEE-06 | The five practice domains defined in the PRD (API Design, Architecture Style, Data Modeling, DBMS Selection, Search Engine Selection) are exhaustive for v1; no additional domains are introduced during this feature's delivery | New domains introduced mid-delivery would require schema and library changes that could destabilize this specification |
| A-CEE-07 | "Evaluation window" for timeliness purposes aligns with the project's OQ-001 open question; this specification assumes the answer will be a duration measured in minutes (under 15), not seconds or hours | If the answer is sub-minute, the stateless-per-evaluation model may need optimization that changes scope |

---

## Out of Scope

The following are explicitly outside the boundary of this feature:

1. **Remediation suggestions** — The engine produces findings; it does not recommend how to fix violations. Remediation guidance is a separate future capability.
2. **Cross-artifact comparison** — The engine evaluates one artifact per run. Detecting drift between a current decision and a prior decision is not part of this feature.
3. **Best practices library authoring or editing** — The engine reads the library; creating, updating, or retiring practices is governed by a separate library management capability.
4. **Trigger classification** — Determining whether an incoming event is high-impact or routine happens upstream of this engine. This engine receives only pre-classified high-impact artifacts.
5. **ADR generation** — The engine produces a compliance assessment; formatting that assessment into an ADR document is the responsibility of the downstream ADR Generator module.
6. **Violation routing and blocking** — Acting on Critical severity findings (blocking, notifying) is handled by the downstream Violation Handler. This engine produces the finding; it does not act on it.
7. **User-facing display of findings** — The compliance assessment is a structured data output consumed by other agent modules. Rendering findings for human reading is the ADR and notification layer's responsibility.
8. **Historical re-evaluation** — Evaluating artifacts from before the agent was activated is out of scope per the PRD historical backfill exclusion.
9. **Workload performance or cost evaluation** — The engine evaluates conformance to approved enterprise patterns; whether a chosen technology meets performance targets or cost budgets is out of scope per PRD.
10. **Non-text artifact evaluation** — Binary, image, or compiled artifacts cannot provide verbatim citations; evaluation of these is not supported in v1.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-CEE-001 | What is the maximum elapsed time from artifact ingestion to completed compliance assessment that is acceptable before it is considered to have impacted the developer workflow? The answer determines the evaluation throughput target and whether scope-limiting rules (FR-CEE-020) need aggressive thresholds. | **[NEEDS CLARIFICATION]** Directly sets the timeliness success criterion and informs how many practices can be evaluated per run before the limit is triggered | Enterprise Architect + Engineering Manager (aligns with PRD OQ-001) |
| OQ-CEE-002 | When the engine encounters a decision artifact from a Claude Code session that is semi-structured conversational text rather than a formal spec or PR payload, what is the minimum structural requirement for that artifact to be accepted as valid input vs. rejected as malformed? | **[NEEDS CLARIFICATION]** Defines the boundary between a processable artifact and a structured failure (FR-CEE-018); without this, the malformed-input rule cannot be operationalized for the Claude Code trigger source | Enterprise Architect + Product Owner (aligns with PRD A-07) |
| OQ-CEE-003 | Is there an approved, ratified enterprise ADR template already in existence that defines the exact fields the compliance assessment schema must map to, or will the schema be defined independently and the ADR template aligned to it? | **[NEEDS CLARIFICATION]** If the template exists and is fixed, the output schema is constrained by it; if the schema is defined first, it drives the template — these produce different field sets and different downstream contracts | Enterprise Architect + Technical Auditor (aligns with PRD A-05) |

---

*Specification prepared following Spec Kit `speckit.specify` methodology. All assumptions documented above are subject to revision upon stakeholder review. Open questions OQ-CEE-001 through OQ-CEE-003 must be resolved before transitioning to technical design. This feature specification is a dependency prerequisite for the ADR Generator, Violation Handler, and Confluence Publisher feature specifications.*