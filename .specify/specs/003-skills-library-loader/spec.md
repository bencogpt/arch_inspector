# Feature Specification: Skills Library Loader

**Feature ID:** FEAT-SLL-001
**Document Status:** Draft
**Version:** 1.0
**Parent PRD:** PRD-AGENT-ARCH-001
**Methodology:** Spec Kit `speckit.specify`
**Skills Library Version at Authoring:** N/A (this feature establishes that capability)

---

## Overview

### Context and Problem Being Solved

Agent Architect evaluates every high-impact architectural decision against a library of enterprise best practices. The credibility of every ADR it produces depends entirely on two guarantees: that the practices used in any given evaluation are **known** (which version, which practices, in what state), and that they are **trusted** (structurally valid, not corrupted, not from an unauthorized source).

Today, no formal loading contract exists for the skills library. Without one, the evaluation engine has no reliable way to know *which* version of the enterprise standards it applied, whether the practice files it consumed were structurally complete, or how to attribute the governing standard in an ADR. This gap directly violates two non-negotiable project principles: **Principle 2 (Enterprise Best Practices Are Versioned, Not Assumed)** and **Principle 7 (Observability Is Non-Negotiable)**.

The Skills Library Loader closes this gap. It is the single, authoritative contract through which every evaluation accesses enterprise practices — and the mechanism by which every ADR can truthfully state, "this decision was evaluated against enterprise standards version X.Y."

### Why This Feature Matters Now

Three conditions make this feature a prerequisite for everything else:

1. **ADR attribution is a hard requirement.** The project constitution mandates that every ADR include the `skills-library-version` at the time of evaluation. That field cannot be populated without a versioned loading mechanism.

2. **Standards change.** Enterprise practices will be updated. Without a versioned loader that pins evaluations to a declared major version, a practice update could silently alter the outcome of in-flight evaluations, making results non-reproducible and audits unreliable.

3. **Structural integrity is a prerequisite for determinism.** The constitution requires that identical inputs always produce identical compliance assessments (NFR-003). Structural validation of practice files at load time is the only way to guarantee that malformed or partially-authored practices never produce undefined evaluation behavior.

---

## Functional Requirements

### Loading & Version Resolution

**FR-SLL-001** — For every evaluation initiated, the loader shall read practice files exclusively from the skills directory associated with the pinned major version for the current environment (development, staging, or production).

**FR-SLL-002** — The pinned major version per environment shall be declared in a configuration file that is readable by the loader and modifiable only by authorized architects.

**FR-SLL-003** — The loader shall resolve the exact full version identifier (major.minor.patch) of the skills library actually loaded during each evaluation and record it as a named output of the loading operation.

**FR-SLL-004** — The loader shall not silently fall back to a different major version if the pinned major version directory is absent or inaccessible — it shall surface a load failure, classify it as a `CRITICAL` operational error, and halt the evaluation.

**FR-SLL-005** — The loader shall support reading skills library content from a Git-tracked versioned directory structure; the source of truth is always the versioned Git content, not a cached or derived copy.

### Schema Validation

**FR-SLL-006** — The loader shall validate every loaded practice file against the enterprise practice schema (JSON Schema Draft-07 or later) before exposing any practice content to the evaluation engine.

**FR-SLL-007** — A practice file that fails schema validation shall be rejected; the loader shall record which file failed, which validation rule was violated, and surface this as a load-time error before any evaluation proceeds.

**FR-SLL-008** — A partial load — where some practice files pass validation and others fail — shall not proceed to evaluation. The loader shall treat any validation failure as a failure of the entire load operation.

**FR-SLL-009** — The schema used for validation shall itself be versioned and co-located with the skills library in the Git repository, such that schema changes are traceable and reviewable.

**FR-SLL-010** — The loader shall validate that every practice file contains, at minimum: a unique practice identifier, a domain classification, a human-readable title, a compliance condition, and a violation severity classification. Absence of any of these fields constitutes a schema validation failure.

### Library Exposure to Evaluation

**FR-SLL-011** — The loader shall expose the loaded library to the evaluation engine as a structured, read-only collection; the evaluation engine shall not have write access to the loaded library content.

**FR-SLL-012** — Every evaluation context shall include, as a named, non-nullable field, the full library version identifier resolved during loading. This field must be present before an evaluation is permitted to proceed.

**FR-SLL-013** — The loader shall expose the complete set of loaded domain namespaces (e.g., API Design, Architecture Style, Data Modeling, DBMS Selection, Search Engine Selection) so that the evaluation engine can request practices by domain without needing to know the internal file structure.

**FR-SLL-014** — The loader shall expose the total count of successfully loaded practices per domain, enabling downstream auditability of the library's completeness at the time of any given evaluation.

### Operational Integrity

**FR-SLL-015** — The loader shall complete its loading and validation operation within a time window that does not contribute meaningfully to the overall evaluation latency target established in the project constitution (ADR generation within 90 seconds of trigger). [NEEDS CLARIFICATION — see OQ-SLL-001]

**FR-SLL-016** — Every load operation shall emit a structured log entry recording: environment, pinned major version, resolved full version, total practices loaded per domain, validation outcome (pass/fail), and elapsed load duration.

**FR-SLL-017** — The loader shall detect and reject practice files that contain duplicate practice identifiers within the same library version — duplicate identifiers constitute a schema validation failure.

**FR-SLL-018** — The loader shall not cache loaded library content across evaluations by default. Each evaluation shall trigger a fresh load to ensure the most current patch version within the pinned major version is used. [NEEDS CLARIFICATION — see OQ-SLL-002]

---

## User Stories

### Primary Actor: Enterprise Architect (Alex)

**US-SLL-001** *(P1)*
As **Alex (Enterprise Architect)**, I want every ADR to declare the exact version of the enterprise best practices library used in its evaluation so that I can verify, during an audit, that the standards in force at the time of decision were correctly applied.

**US-SLL-002** *(P1)*
As **Alex (Enterprise Architect)**, I want to pin each environment to a specific major version of the skills library so that a standards update in the library does not silently alter evaluation outcomes for in-flight work until I explicitly advance the pin.

**US-SLL-003** *(P2)*
As **Alex (Enterprise Architect)**, I want to be notified immediately when the skills library fails to load due to validation errors so that I can identify and correct a malformed practice file before evaluations are blocked.

**US-SLL-004** *(P2)*
As **Alex (Enterprise Architect)**, I want practice files that fail structural validation to be rejected entirely rather than partially loaded so that no evaluation proceeds on incomplete or malformed practice definitions.

### Primary Actor: Senior Developer (Jordan)

**US-SLL-005** *(P1)*
As **Jordan (Senior Developer)**, I want the ADR generated for my spec or PR to tell me which version of the enterprise standards was applied so that I understand the basis of any compliance decision and can reference the same standards when reviewing feedback.

**US-SLL-006** *(P3)*
As **Jordan (Senior Developer)**, I want the agent to fail clearly and visibly — not silently — when it cannot load its standards library so that I know the evaluation did not occur rather than assuming a silent pass.

### Primary Actor: Technical Auditor (Taylor)

**US-SLL-007** *(P1)*
As **Taylor (Technical Auditor)**, I want every ADR to contain a traceable, immutable reference to the exact skills library version used so that I can reconstruct the standards environment for any past evaluation during an audit.

**US-SLL-008** *(P2)*
As **Taylor (Technical Auditor)**, I want the loader to record which practice domains and how many practices were loaded per evaluation so that I can detect if a library was incomplete at the time of an evaluation.

### Error & Edge Case Flows

**US-SLL-009** *(P1)*
As **Alex (Enterprise Architect)**, I want the loader to halt and raise a critical operational error — not silently skip — when the pinned major version directory cannot be found, so that a misconfigured environment is immediately visible rather than producing undefined evaluation behavior.

**US-SLL-010** *(P2)*
As **Morgan (DevOps Engineer)**, I want load failures to be structured and machine-readable so that monitoring systems can detect and alert on library loading problems without requiring manual log parsing.

---

## User Scenarios & Acceptance Criteria

### Scenario 1: Successful Load on High-Impact Trigger

**Story Reference:** US-SLL-001, US-SLL-005, US-SLL-007

> **Given** the agent is running in the production environment, pinned to major version `2` of the skills library
> **When** a high-impact trigger event initiates an evaluation
> **Then** the loader reads all practice files from the major version `2` directory, validates all files against the current schema, resolves the full version identifier (e.g., `2.4.1`), and exposes the loaded library and version identifier to the evaluation engine.

**Verification:**
- The evaluation engine receives a non-null library version identifier (e.g., `2.4.1`) before evaluation begins
- The evaluation engine cannot proceed if the version identifier is absent
- The generated ADR contains `skills-library-version: 2.4.1`
- A structured load log entry is emitted with all required fields (environment, pinned version, resolved version, practice counts per domain, load duration)
- The ADR in Confluence references version `2.4.1` in the skills library attribution field

---

### Scenario 2: Malformed Practice File Blocks Evaluation

**Story Reference:** US-SLL-004, US-SLL-006, US-SLL-009

> **Given** a new practice file was recently added to the skills library with a missing `compliance-condition` field, which is required by the schema
> **When** the next high-impact trigger event initiates a load operation
> **Then** the loader validates all practice files, identifies the malformed file, rejects the entire load, and does not expose any library content to the evaluation engine.

**Verification:**
- The evaluation engine does not receive any library content
- No ADR is generated for the triggering event
- The operational error log records: the name of the failing file, the specific schema rule violated (`compliance-condition` missing), the classification `CRITICAL`, and a timestamp
- Alex receives a notification (via the configured alert channel) identifying the failing file and rule
- The triggering event is preserved in the event queue for retry once the file is corrected
- Jordan receives a visible failure notification for their triggering event with an explanation that evaluation could not proceed

---

### Scenario 3: Pinned Major Version Directory Not Found

**Story Reference:** US-SLL-009, US-SLL-010

> **Given** the production environment is pinned to major version `3`, but the skills directory only contains a `v2` directory (no `v3` has been created yet)
> **When** a high-impact trigger event initiates a load operation
> **Then** the loader does not fall back to version `2`, raises a `CRITICAL` operational error, halts the evaluation, and does not generate an ADR.

**Verification:**
- No ADR is generated
- No evaluation proceeds
- Operational log records: environment (`production`), pinned version (`3`), outcome (`CRITICAL — version directory not found`), no fallback attempted
- Structured log entry is machine-parseable by the monitoring system
- Authorized stakeholders are notified of the critical failure
- The triggering event remains in queue for retry

---

### Scenario 4: Version Identifier Exposed Correctly Across All Domains

**Story Reference:** US-SLL-001, US-SLL-007, US-SLL-008

> **Given** the skills library version `2.4.1` contains practice files across all five domains (API Design: 12 practices, Architecture Style: 8 practices, Data Modeling: 10 practices, DBMS Selection: 6 practices, Search Engine Selection: 5 practices)
> **When** the loader completes a successful load operation
> **Then** the evaluation engine can access practices filtered by any of the five named domains, the version identifier `2.4.1` is present in the evaluation context, and the domain practice counts are recorded in the load log.

**Verification:**
- Each of the five domains returns the correct practice count when queried
- No practice from domain A is returned when domain B is queried
- The version identifier is identical across all five domain queries
- The load log entry records: API Design=12, Architecture Style=8, Data Modeling=10, DBMS Selection=6, Search Engine Selection=5
- Total loaded practices (41) is recorded in the load log

---

### Scenario 5: Duplicate Practice Identifier Detected

**Story Reference:** US-SLL-004, US-SLL-009 (edge case)

> **Given** two practice files within the same major version directory both declare the practice identifier `API-001`
> **When** the loader processes the library
> **Then** the loader rejects the entire load, records the duplicate identifier and both source file names in the error log, and does not proceed to evaluation.

**Verification:**
- Load operation fails with explicit duplicate-identifier error
- Error log identifies: the duplicated identifier (`API-001`), both conflicting file names
- No partial load is exposed to the evaluation engine
- Alex is notified of the conflict

---

### Scenario 6: Version Attribution Persists in Published ADR

**Story Reference:** US-SLL-001, US-SLL-007

> **Given** an evaluation completes successfully using skills library version `2.4.1` and an ADR is generated
> **When** the ADR is published to Confluence
> **Then** the Confluence page contains a non-editable, clearly labeled field showing `Skills Library Version: 2.4.1` that remains immutable after publication (per the constitution's create-only ADR policy).

**Verification:**
- The published Confluence ADR page contains `Skills Library Version: 2.4.1`
- The version field is present regardless of whether the ADR status is Accepted, Accepted with Violations, or Blocked
- The version field cannot be updated by a subsequent edit (create-only policy enforced)
- Taylor can locate the ADR by library version in a Confluence search

---

## Success Criteria

### Correctness

| Criterion | Target |
|---|---|
| Percentage of generated ADRs that contain a valid, non-null skills library version identifier | 100% |
| Percentage of load operations that correctly reject schema-invalid practice files | 100% |
| Rate at which a partial library (one file failing validation) results in any evaluation proceeding | 0% |
| Rate at which a missing pinned-version directory results in a silent fallback evaluation | 0% |

### Auditability

| Criterion | Target |
|---|---|
| Percentage of load operations that produce a complete structured log entry | 100% |
| Percentage of ADRs where the library version can be traced back to a specific Git commit | 100% |
| Time for Taylor to locate the library version used for any given ADR in Confluence | ≤ 30 seconds |

### Operational Reliability

| Criterion | Target |
|---|---|
| Load failures that result in a structured, machine-readable error record | 100% |
| Time from load failure to architect notification | ≤ 5 minutes |
| Load operations that complete within the acceptable latency budget | ≥ 99% |
| Triggering events lost (not queued for retry) following a load failure | 0% |

### Standards Governance

| Criterion | Target |
|---|---|
| Evaluations that proceed under a different major version than the environment pin | 0% |
| Practice files containing duplicate identifiers that pass validation and reach the evaluation engine | 0% |
| Environments where major version pin is undeclared or ambiguous at evaluation time | 0% |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-SLL-01 | The skills library directory structure is Git-tracked and uses a versioned subdirectory convention (e.g., `/skills/v2/`, `/skills/v3/`) that the loader can resolve by major version number | A flat or inconsistently named directory structure would require schema changes to the loader's version-resolution contract |
| A-SLL-02 | The enterprise practice schema (JSON Schema Draft-07) already exists or will be authored as part of this feature; it is not inherited from an external system | If schema ownership falls outside this project, a dependency and governance process must be established |
| A-SLL-03 | Each environment (development, staging, production) maps to exactly one pinned major version at any given time; split-version environments (A/B testing different library versions) are not required | Supporting multiple concurrent pinned versions per environment would significantly expand the version-resolution requirement |
| A-SLL-04 | The five practice domains (API Design, Architecture Style, Data Modeling, DBMS Selection, Search Engine Selection) are fixed and known at feature delivery time; new domains are added via library updates, not loader logic changes | If new domains require loader code changes to be recognized, the loader is not domain-agnostic and NFR-007 (no code changes for practice updates) is violated |
| A-SLL-05 | "Per-evaluation loading" (FR-SLL-018) is the safe default, accepting the performance overhead in exchange for currency of practice content; caching will only be introduced if performance constraints demand it | If load latency proves unacceptable, caching with a defined invalidation strategy must be specified |
| A-SLL-06 | The notification channel for load-failure alerts to architects is the same channel already configured for violation alerts in the broader Agent Architect system (per PRD Assumption A-09) | If a separate alerting channel is required for operational errors, a distinct notification integration must be designed |
| A-SLL-07 | A "major version pin" refers to the highest patch version available within that major version directory at load time; the loader does not need explicit minor/patch pinning | If teams need to pin to a specific minor or patch version, the version-resolution logic requires a more granular pinning mechanism |

---

## Out of Scope

The following are explicitly excluded from this feature specification:

1. **Practice file authoring interface** — This feature specifies how the library is loaded and validated, not how architects create or edit practice files. Authoring workflows remain manual via Git.
2. **Library version migration tooling** — This feature does not specify how existing practice files are migrated when the schema is updated or a new major version is introduced.
3. **Cross-environment version synchronization** — Ensuring that the same library version is deployed consistently across environments is a DevOps/release concern, not a loader concern.
4. **Practice content evaluation logic** — The loader exposes practices to the evaluation engine; it does not interpret, score, or apply practices. That responsibility belongs to the evaluation engine.
5. **Historical library version retrieval** — The loader always uses the current state of the pinned major version directory. Reconstructing the exact library state for a past evaluation is an audit/archival concern, not a loader concern. (ADR version attribution satisfies the traceability requirement.)
6. **Dynamic practice reloading during an active evaluation** — Once a load operation begins for an evaluation, the library content is fixed for that evaluation's lifecycle. Mid-evaluation library changes are not detectable or applicable.
7. **Library content diffing and change notification** — Alerting architects when a new patch version contains changed practices is out of scope; version control history in Git provides this capability natively.
8. **Multi-tenant or per-project library isolation** — Per PRD Assumption A-08, all projects share a single enterprise library in v1.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-SLL-001 | What is the maximum acceptable elapsed time for a library load-and-validate operation, expressed as a percentage of the 90-second total evaluation budget? The answer determines whether load-time performance is a functional constraint that must be measured and enforced, or whether it is implicitly covered by the overall SLA. | **[NEEDS CLARIFICATION]** Determines whether FR-SLL-015 needs a hard numeric threshold and whether load performance becomes a testable acceptance criterion | Enterprise Architect + Engineering Manager |
| OQ-SLL-002 | Under what conditions, if any, is intra-session caching of loaded library content acceptable? For example: is it acceptable to reuse a loaded library for all evaluations within a single pipeline run, or must every evaluation trigger an independent load? | **[NEEDS CLARIFICATION]** Determines FR-SLL-018's caching policy; caching per pipeline run is a meaningful performance optimization but requires a defined cache-invalidation contract to avoid using stale practices | Enterprise Architect |
| OQ-SLL-003 | Should load-failure notifications (FR-SLL-007 / US-SLL-003) go to the same notification channel as violation alerts, or does the organization require operational errors (agent health) to be separated from architectural compliance alerts? | **[NEEDS CLARIFICATION]** Determines whether a second notification integration is in scope or whether operational alerts piggyback on the existing channel; has direct impact on notification routing configuration design | Enterprise Architect + DevOps Engineer |

---

*Document prepared following Spec Kit `speckit.specify` methodology. All assumptions are documented and subject to revision upon stakeholder review. Open questions must be resolved before transitioning to technical design. This specification is subject to the constraints of the Agent Architect Project Constitution v1.0.0.*