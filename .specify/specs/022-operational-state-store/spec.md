# Feature Specification: Operational State Store

**Document ID:** SPEC-AGENT-ARCH-OSS-022
**Status:** Draft — contingent on Constitution Amendment CA-001 ratification
**Version:** 1.0
**Date:** 2026-05-20
**Parent PRD:** PRD-AGENT-ARCH-001
**Parent Plan Amendment:** PLAN-AMEND-001
**Constitution Dependency:** §3.2 (amended) and new §4.4
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

Agent Architect produces five categories of machine-readable, mutable operational records that have no natural home under the unamended Constitution:

1. Violation register entries (one per detected violation, status mutates over the violation's lifecycle)
2. ADR identifier sequence counters (one per Confluence space per calendar year)
3. Evaluation run history (the correlation chain that makes re-evaluation per FR-RD-006 possible)
4. Override pending state for non-PR triggers (the R-13 alternative path)
5. Trigger event audit ledger (FR-028, with the 7-year retention floor from NFR-004 / R-14)

Under the unamended Constitution §3.2, all five were forced into Confluence pages, page properties, or polling loops because Confluence was the only permitted persistent write target. Constitution Amendment CA-001, proposed in PLAN-AMEND-001 and pending Guild vote, permits a single dedicated Operational State Store for these categories.

This specification defines what that store must do contractually, without prescribing implementation technology. Technology selection (PostgreSQL 15+) lives in PLAN-AMEND-001 §1.1; this document defines the requirements that the chosen technology must satisfy.

### Why This Feature Matters Now

The store is the unblocker for four downstream spec revisions:

- Spec 011 (Violation Register) — full rewrite to consume the store
- Spec 021 (Violation Register Query Interface) — major simplification, becomes a real query API
- Spec 010 (ADR Generator) — identifier-assignment FRs simplify with sequence semantics
- Spec 017 (Remediation Detector) — register reads switch from Confluence scrape to query

Until this store's contract is defined, none of those revisions can begin. Three pre-existing architectural debts dissolve once it exists:

- The P3 spike on Confluence violation-register query performance becomes unnecessary.
- ADR identifier assignment under NFR-006's 20-concurrent target stops depending on wiki-page optimistic locks.
- The 7-year audit retention promise (NFR-004 via R-14) becomes credible.

---

## Functional Requirements

### Persistence Scope

**FR-OSS-001** — The store shall persist records exclusively from the five categories enumerated in Constitution §4.4: violation register entries, ADR identifier sequence counters, evaluation run history, override pending state, and trigger event audit ledger entries. Records belonging to any other category shall be rejected at the write boundary.

**FR-OSS-002** — The store shall never persist Architecture Decision Record bodies. ADR bodies remain canonically in Confluence per Constitution Principle 6. The store may hold ADR identifiers, status values, originating-evaluation references, and Confluence page URLs — but not the ADR's prose content.

**FR-OSS-003** — The store shall never persist source code content as defined in Resolution R-05 (raw diff lines, source file content). This boundary is not relaxed by Amendment CA-001.

**FR-OSS-004** — The store shall never persist secrets, credentials, signing keys, or any data classified as sensitive by Constitution §4.3.

### Record Lifecycle & Mutability

**FR-OSS-005** — Records in the trigger event audit ledger and evaluation run history shall be append-only. The application interface shall not expose update or delete operations for these record categories.

**FR-OSS-006** — Records in the violation register shall be updatable. Permitted mutations are limited to: status transitions following the canonical state machine (Resolution R-04 / R-19), resolution timestamps, resolving-evaluation-run references, and override references. The originally-recorded `detected_at`, `severity`, `practice_id`, `domain`, `deviation_description`, and `citation` fields shall be immutable after first commit.

**FR-OSS-007** — Records in the override pending state shall be append-only. Once submitted, an override is either accepted (and permanently recorded against the violation) or rejected; it is never updated in place.

**FR-OSS-008** — The ADR identifier sequence counter shall support atomic read-and-increment. The operation shall return the newly-assigned value within a single transaction, preventing collision under concurrent invocation.

### Consistency & Concurrency

**FR-OSS-009** — Writes performed within a single application-level transaction shall be atomic — all succeed or all fail. Cross-record writes within a single evaluation (e.g., persisting an evaluation run together with the violations it discovered and the ADR identifier it consumed) shall execute in one transaction.

**FR-OSS-010** — The store shall sustain NFR-006's 20-concurrent-evaluation target without collision on ADR identifier assignment and without lost writes to the violation register or audit ledger.

**FR-OSS-011** — Read operations shall return committed data only. Uncommitted writes from concurrent transactions shall not be visible to readers.

### Query Patterns

**FR-OSS-012** — The store shall support violation register queries filtered by any combination of: time range, domain, severity, project, and status. These are the five FR-029 query dimensions.

**FR-OSS-013** — Violation register queries at v1 projected scale (12 months of history across 10 projects) shall return within the latency target defined in spec 021's Success Criteria. Nominal queries shall not require full-table scans.

**FR-OSS-014** — The store shall support navigation in both directions across the chain `trigger_event → evaluation_run → violation → adr_identifier`, enabling audit traceability from any of the four anchors.

### Retention & Archival

**FR-OSS-015** — The store shall retain trigger event audit ledger and evaluation run records for a minimum of 7 years from record creation, per NFR-004 and Resolution R-14.

**FR-OSS-016** — Records older than 90 days may be migrated to cold storage provided that (a) the records remain queryable through the same query interface, and (b) the cold-record access pattern has a documented latency expectation distinct from hot-record access.

**FR-OSS-017** — The violation register and the ADR identifier sequence shall not be subject to automatic archival; they remain in hot storage for the active life of the system.

### Backup & Recovery

**FR-OSS-018** — The store shall be backed up on a schedule that satisfies the RPO target documented in PLAN-AMEND-001 OQ-AMEND-003. Backup integrity shall be verified by restore tests on a defined cadence.

**FR-OSS-019** — A restore operation shall recover the store to a point-in-time within the RPO window without manual reconstruction of records.

### Access Control

**FR-OSS-020** — Write access to the store shall be granted only to the Agent Architect runtime identity. No human user, no other service, and no operator role shall hold write credentials.

**FR-OSS-021** — Read access shall be granted to (a) the Agent Architect runtime identity, (b) the violation register query interface defined in spec 021, and (c) authorized reporting and audit roles defined in NFR-005.

**FR-OSS-022** — All access to the store — read and write — shall be authenticated. Anonymous and shared-credential access shall not be permitted.

### Observability

**FR-OSS-023** — Every write operation against the store shall be logged via the structured observability logger (spec 005) with at minimum: operation type, record category, transaction outcome, and elapsed time.

**FR-OSS-024** — The store shall expose a health indicator usable by spec 001 (Webhook Ingestion Gateway) and spec 002 (Async Job Queue) to determine whether downstream evaluation work may proceed.

### Failure Modes

**FR-OSS-025** — When the store is unavailable, the async job queue (spec 002) shall hold evaluation jobs without loss. The agent shall not silently drop events or commit partial evaluation records.

**FR-OSS-026** — When the store recovers from unavailability, queued evaluations shall resume processing in receipt order, subject to the deduplication semantics defined in spec 001.

**FR-OSS-027** — When a write fails due to a constraint violation (e.g., duplicate primary key, forbidden category per FR-OSS-001, immutable-field mutation per FR-OSS-006), the failure shall be logged and the calling component shall receive a deterministic error response — never a silent failure or a partial commit.

### Schema Evolution

**FR-OSS-028** — The store schema shall be explicitly versioned. Every deployed instance shall carry a schema version identifier accessible via the health indicator.

**FR-OSS-029** — Schema migrations shall be backward-compatible within a major version. A new column may be added without breaking existing readers; an existing column shall not be removed or have its type changed without a major version bump and an explicit migration plan.

---

## User Stories

### Epic: Reliable Operational State

**US-OSS-001** *(P1)*
As **Alex (Enterprise Architect)**, I want violation register queries to return current, complete, and correct results so that I can trust the register as the system of record for open architectural debt — not a stale view of a wiki page.

**US-OSS-002** *(P1)*
As **Taylor (Technical Auditor)**, I want the trigger event audit ledger to be queryable across the full 7-year retention period so that I can satisfy any audit-window request without telling auditors that older records have been moved to an inaccessible archive.

**US-OSS-003** *(P1)*
As **Sam (Engineering Manager)**, I want concurrent evaluations to never collide on ADR identifier assignment so that two simultaneous PRs do not produce two ADRs sharing one identifier — which would corrupt the audit chain.

**US-OSS-004** *(P2)*
As **Morgan (DevOps Engineer)**, I want documented backup and restore procedures with verified restore tests so that a store failure does not become a data-loss incident.

**US-OSS-005** *(P2)*
As **Alex (Enterprise Architect)**, I want the store to reject any write outside the five permitted categories so that the §4.4 boundary cannot be eroded by well-intentioned future code changes.

**US-OSS-006** *(P2)*
As **Jordan (Senior Developer)**, I want my remediated violations to be marked `RESOLVED` in the store within the same evaluation run that produced the resolution so that the violation register and the published ADRs cannot diverge.

**US-OSS-007** *(P3)*
As **Morgan (DevOps Engineer)**, I want the store to expose a health indicator that the rest of the agent honors so that store maintenance windows do not silently drop trigger events.

---

## User Scenarios & Acceptance Criteria

### Scenario OSS-1: Concurrent ADR Identifier Assignment Produces No Collisions

**Story Reference:** US-OSS-003

> **Given** twenty high-impact evaluations complete simultaneously, each requiring an ADR identifier from the same Confluence space in the same calendar year
> **When** the ADR Generator requests an identifier from the store for each evaluation
> **Then** twenty distinct, sequential identifiers are returned, none duplicated, none skipped, and each persisted evaluation correctly references its assigned identifier.

**Verification:**
- Twenty distinct identifiers returned
- Identifiers form a contiguous sequence within the (space, year) scope
- No two evaluation records reference the same identifier
- All twenty transactions commit; none roll back due to collision
- No fallback retry path is invoked

---

### Scenario OSS-2: Violation Register Query Returns Correct Filtered Results

**Story Reference:** US-OSS-001

> **Given** the violation register contains a representative dataset of 12 months of violations spanning 10 projects, all five practice domains, and all three severity tiers
> **When** an authorized reader queries the register filtered by project, severity = `CRITICAL`, status = `OPEN`, and time range covering the last 30 days
> **Then** the store returns only the matching records, the response time satisfies spec 021's latency target, and the result set is consistent with a count query over the same filter.

**Verification:**
- Result set contains only records matching every filter dimension
- Result count matches an independent count query
- Response time within spec 021's documented latency target
- No records are missing from the result set due to indexing gaps
- No full-table scan is required to satisfy the query

---

### Scenario OSS-3: Forbidden Write Category Is Rejected at the Boundary

**Story Reference:** US-OSS-005

> **Given** a hypothetical future code path attempts to persist an ADR body (a category not enumerated in Constitution §4.4) into the store
> **When** the write reaches the store interface
> **Then** the write is rejected with a deterministic error, no record is created, the rejection is logged via spec 005, and the calling code receives an explicit forbidden-category response.

**Verification:**
- Zero records written
- Spec-005 log entry exists with category, calling component identity, and rejection reason
- Error response is structured and deterministic — never a generic 500 or silent drop
- The §4.4 boundary holds against the attempted write
- The rejection is replayable in a test fixture

---

### Scenario OSS-4: Store Unavailability Queues Without Loss

**Story Reference:** US-OSS-007

> **Given** the store enters an unavailable state for an outage window of N minutes
> **When** trigger events continue to arrive at the webhook gateway during the window
> **Then** events are enqueued via spec 002 without loss, the store health indicator reflects the unavailability, no partial evaluation records are persisted, and upon store recovery the queued evaluations resume processing in receipt order.

**Verification:**
- Zero trigger events dropped during the outage window
- Zero partial evaluation records exist in the store post-recovery
- Health indicator transitions reflect both degradation and recovery within FR-OSS-024's expectations
- Processing order post-recovery matches receipt order pre-outage, subject to spec 001 deduplication

---

### Scenario OSS-5: 5-Year-Old Trigger Event Remains Queryable

**Story Reference:** US-OSS-002

> **Given** a trigger event record was created 5 years ago and has since been migrated to cold storage per FR-OSS-016
> **When** an authorized auditor queries the trigger event audit ledger by ingestion identifier
> **Then** the record is returned, the data is complete and faithful to its original write, and the response time complies with the documented cold-record latency expectation.

**Verification:**
- Record content matches the original write field-for-field
- Query succeeds via the same query interface used for hot records — no separate tool required
- Cold-record latency expectation is documented and met
- Auditor receives no indication that older records are second-class

---

### Scenario OSS-6: Violation Status Transition Is Atomic With Its Evaluation Run

**Story Reference:** US-OSS-006

> **Given** a re-evaluation run determines that a previously `OPEN` violation now passes
> **When** the agent persists the new evaluation run and updates the violation's status to `RESOLVED`
> **Then** both writes occur within a single transaction — either both are visible to subsequent readers, or neither is.

**Verification:**
- No reader observes the new evaluation run without also observing the violation's `RESOLVED` status
- No reader observes the `RESOLVED` status without also observing the new evaluation run
- On transaction failure, neither write is visible
- The pair is observable as a single atomic event in the spec-005 log stream

---

## Success Criteria

### Concurrency

| Metric | Target |
|---|---|
| Distinct ADR identifiers under 20-concurrent assignment | 20/20, no collision, no gap |
| Cross-record evaluation writes that observe atomic-commit semantics | 100% |

### Query Performance

| Metric | Target |
|---|---|
| FR-029 5-dimension query response at v1 scale | Within spec 021's latency target [NEEDS CLARIFICATION — see OQ-OSS-001] |
| Full-table-scan operations under nominal violation register queries | 0 |

### Boundary Enforcement

| Metric | Target |
|---|---|
| Writes accepted for categories outside Constitution §4.4 | 0 |
| ADR body writes accepted | 0 |
| Source code content writes accepted | 0 |

### Retention & Recovery

| Metric | Target |
|---|---|
| Trigger event records queryable at 7 years from creation | 100% |
| Restore success rate from verified backup tests | 100% within RPO/RTO targets |

### Observability

| Metric | Target |
|---|---|
| Store write operations with a corresponding spec-005 log entry | 100% |
| Health indicator discrepancy between actual and reported state | ≤ 30 seconds |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-OSS-01 | Constitution Amendment CA-001 has been ratified by the Enterprise Architecture Guild before any implementation work on this spec begins | Without ratification this spec is non-load-bearing; no implementation proceeds per PLAN-AMEND-001 §Phase 0 |
| A-OSS-02 | The store is operated by an existing enterprise DBA team; provisioning, patching, and routine operations are outside this spec's scope | If no operator team exists, scope expands to include an operations runbook |
| A-OSS-03 | The structured observability logger (spec 005) is the canonical observability stream and the store does not need to ship its own separate logs | If spec 005 cannot accept store-internal write events, an independent shipping path is required |
| A-OSS-04 | The async job queue (spec 002) is the buffer that absorbs store unavailability; the store itself does not need to implement client-side queuing | If spec 002 does not durably hold events during a store outage, FR-OSS-025 requires a different mechanism |
| A-OSS-05 | The store's authentication uses the enterprise identity provider already in use for Confluence and GitLab service accounts | If a new identity surface is required, scope expands to include identity integration |
| A-OSS-06 | The FR-029 latency target will be defined in spec 021's Success Criteria; this spec defers to that target rather than defining its own | If spec 021 leaves the target undefined, OQ-OSS-001 must be resolved here before implementation |

---

## Out of Scope

The following are explicitly excluded:

1. **ADR body persistence.** Lives in Confluence per Principle 6, unchanged.
2. **Skills library storage.** Lives in Git per Resolution R-17, unchanged.
3. **Job queue.** Lives in Redis per spec 002, unchanged.
4. **Source code content persistence.** Forbidden everywhere per §4.3.
5. **Cross-store distributed transactions.** No two-phase commit between the store and Confluence; the store's transactional guarantees end at its own boundary, and idempotency is the mechanism that reconciles the two systems.
6. **User-facing query interface.** Spec 021 owns the query API; this spec defines only the store contract beneath it.
7. **Architectural health report content.** Spec 020 owns report generation; this spec is its data source, not its renderer.
8. **Schema migration tooling and DDL authoring conventions.** Belong to the implementation phase per PLAN-AMEND-001, not this spec.
9. **Multi-region replication topology.** v1 is single-region; replication is a future operational concern.
10. **Disaster recovery runbook.** Spec defines requirements; the runbook is an operational artifact owned by the DBA team.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-OSS-001 | What is the maximum acceptable response time for an FR-029 5-dimension violation register query at v1 scale (12 months × 10 projects)? Spec 021 may define this; if not, it must be defined here. **[NEEDS CLARIFICATION]** | Determines indexing strategy and whether the query interface needs caching | Enterprise Architect + Engineering Manager |
| OQ-OSS-002 | Does the violation register store the `decision_context` and `citation` excerpts verbatim, or as references back to the trigger event ledger? Verbatim duplicates data; reference adds a join. **[NEEDS CLARIFICATION]** | Affects schema normalization and the self-containedness of audit records | Enterprise Architect + Technical Auditor |
| OQ-OSS-003 | Are field-level encryption requirements (PLAN-AMEND-001 OQ-AMEND-004) mandatory for `decision_context` and `citation` fields, or is at-rest encryption at the store level sufficient? **[NEEDS CLARIFICATION]** | Determines whether application-layer cryptography is required | Security + Enterprise Architect |

---

## Quality Checklist

- [x] No implementation details (no SQL DDL, no library names, no API surfaces)
- [x] Focused on functional contract, not technology
- [x] All requirements are testable
- [x] Success criteria are measurable
- [x] All mandatory sections completed
- [x] Maximum 3 [NEEDS CLARIFICATION] markers

---

*Specification prepared following Spec Kit `speckit.specify` methodology. Governed by Project Constitution: Agent Architect v1.0.0 (pending Amendment CA-001). Implementation contingent on PLAN-AMEND-001 Phase 0 ratification. This spec is the dependency prerequisite for the planned rewrites of specs 011 and 021 and the planned revisions of specs 010, 017, and 020.*
