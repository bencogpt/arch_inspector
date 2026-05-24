# Plan Amendment 001 — Operational State Store

**Document ID:** PLAN-AMEND-001
**Methodology:** Spec Kit `speckit.plan` (amendment)
**Status:** Draft — pending Enterprise Architecture Guild ratification
**Version:** 0.1
**Date:** 2026-05-19
**Supersedes:** Resolution R-10 (full), R-11 (mechanism only)
**Refines:** Resolutions R-13, R-14
**Depends On:** Constitution Amendment CA-001 (proposed below in Phase 0)

---

## Motivation

The current architecture forces three categories of mutable, query-heavy operational state into Confluence because Constitution §3.2 forbids writes to any persistent store other than Confluence:

1. **Violation register** — modelled as a Confluence structured-table page (R-10). A P3 roadmap spike already exists solely to validate whether Confluence can survive the FR-029 query load at 12 months × 10 projects scale.
2. **ADR identifier sequence counter** — modelled as a Confluence page property accessed via optimistic-lock-on-page-version (R-11), retried on conflict for every concurrent ADR generation.
3. **Override pending state for non-PR triggers** — modelled as a 30-second polling loop over Confluence draft pages (R-13, second clause).

Confluence is a wiki. It is being used as a database, and the architectural debt is concentrated at this seam. The original §3.2 prohibition existed to prevent the agent from becoming a sprawling owner of decision data outside its institutional-memory mandate. It did not intend to prohibit a single, scoped operational store for machine-readable mutable records.

This amendment narrows §3.2 to its actual intent — *ADRs and human-readable institutional memory live in Confluence* — and permits one dedicated Operational State Store for the closed set of operational records listed below. **Constitution Principle 6 (create-only ADR pages) is unchanged.**

---

## Phase 0 — Constitution Amendment CA-001

### Change 1: §3.2 Forbidden Patterns

**Current language:**

> Direct database writes by the agent to any system other than Confluence

**Replacement language:**

> Direct database writes by the agent to any persistent store other than (a) Confluence — for ADRs, supersession notices, architectural health reports, and other human-readable institutional artifacts; or (b) the designated Operational State Store — for machine-readable mutable operational records as defined in §4.4. Writes to any other persistent store remain forbidden.

### Change 2: New §4.4 Operational State Store

A new section is added to the Architecture chapter:

> **§4.4 — Operational State Store.** A single dedicated persistent store is permitted for mutable operational state. Its scope is closed and exhaustive:
>
> 1. Violation Register entries (FR-026, FR-027, FR-029)
> 2. ADR identifier sequence counters (FR-017)
> 3. Evaluation run history for re-evaluation correlation (FR-RD-006)
> 4. Override pending state (replacement for R-13 polling path)
> 5. Trigger event audit ledger (FR-028, NFR-004 retention)
>
> The store must not be used to persist ADR content, source code content (§4.3 unchanged), or any category not enumerated above. ADRs remain canonically in Confluence; the store may hold ADR identifier and status pointers but never ADR page bodies.

### Change 3: Principle 6 — unchanged

Create-only operations on ADR pages remain in force. The supersession pattern (R-01) is unchanged. No edits to published ADR bodies under any circumstances.

### Governance gate

Per the Constitution preamble, an amendment requires a two-thirds majority of listed role owners. This amendment is held pending vote. **No implementation work in Phases 1–4 below may begin until ratification.**

---

## Phase 1 — Technical Architecture

### 1.1 Store technology

**Selected:** PostgreSQL 15+.

| Requirement | Fit |
|---|---|
| FR-029 query pattern (time × domain × severity × project × status) | Native relational, B-tree composite indexes |
| NFR-006 concurrency (20 simultaneous evaluations writing register + sequence) | Real transactional semantics; no wiki-page optimistic-lock retries |
| NFR-004 7-year retention | Standard year-partitioning + cold-storage offload path |
| Constitution §3.x enterprise on-prem alignment | Mature on-prem deployment story; many enterprise DBAs |

Rejected alternatives:

- **SQLite** — fails NFR-006 under concurrent worker writes.
- **NoSQL document store** — query pattern is fundamentally relational on enumerated dimensions.
- **Event log only (Kafka/equivalent)** — register needs point queries and updates, not just append.

### 1.2 Initial schema (single schema `agent_architect`)

```
trigger_events       (id, source, signal_id, classification, project_id,
                      artifact_reference, decision_context, received_at,
                      hmac_verified)

evaluation_runs      (id, trigger_event_id FK, skills_library_version,
                      overall_compliance, highest_severity,
                      reasoning_chain_summary, evaluated_at)

violations           (id, evaluation_run_id FK, practice_id, practice_name,
                      domain, severity, status, adr_id,
                      deviation_description, citation,
                      detected_at, resolved_at, resolved_by_run_id FK,
                      override_id FK)

adr_sequence         (space_key, year, current_seq)  — PK (space_key, year)

overrides            (id, violation_id FK, authority, justification,
                      risk_acceptance, submitted_at)
```

Indexes cover FR-029 filter dimensions: `(project_id, status)`, `(domain, severity)`, `(detected_at)`, plus `(adr_id)` for register-to-ADR navigation.

### 1.3 What stays in Confluence

Unchanged:
- ADR pages (create-only per Principle 6)
- Supersession child pages (R-01)
- Architectural Health Reports (spec 020 still publishes there)

### 1.4 What stays in Redis

Unchanged: the async job queue (spec 002). Redis remains ephemeral infrastructure, not a system of record.

### 1.5 What stays in Git

Unchanged: the skills library (`/skills/v{major}/*.yaml`), all configuration (`/config/`).

### 1.6 Observability boundary

The structured JSON activity log (Principle 7, spec 005) still ships to stdout for the enterprise logging platform. The Operational State Store is the **authoritative** record for register, override, and ADR-ID state; logs remain the cross-cutting observability stream.

---

## Phase 2 — Resolution Updates

### R-19 — Violation Register Storage *(supersedes R-10)*

The violation register is persisted in the Operational State Store (`violations` table). Confluence is no longer used for register storage. FR-029 query dimensions are served by direct SQL on indexed columns. The R-10 carve-out language ("register is not an ADR; mutable page treated as exception to Principle 6") is retired — there is no longer a mutable Confluence page to justify.

### R-20 — ADR Identifier Assignment *(supersedes R-11 mechanism, preserves format)*

Identifier format `{SPACE_KEY}-ADR-{YYYY}-{SEQ:04d}` is unchanged. Sequence allocation is performed via `UPDATE adr_sequence SET current_seq = current_seq + 1 WHERE space_key = ? AND year = ? RETURNING current_seq` inside the same transaction as evaluation persistence. The Confluence-page-property optimistic-lock mechanism is retired.

### R-21 — Override Interface *(refines R-13)*

GitLab PR comment protocol (`[AGENT-ARCH-OVERRIDE] justification: …`) is unchanged for PR-originated triggers. For SDD-spec and Claude Code triggers with no associated PR, override is submitted via a dedicated authenticated CLI/API call that writes to the `overrides` table; the agent watches that table for new rows. The 30-second Confluence-draft-page polling loop is retired.

### R-14 — clarified

NFR-004 7-year retention applies to:
- `trigger_events` and `evaluation_runs` partitions (year-partitioned, cold-storage offload after 90 days)
- the existing structured log archive (unchanged)

The two streams are correlated via `trigger_event.id`.

### Unaffected resolutions

R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-09, R-12, R-15, R-16, R-17, R-18 — no change.

---

## Phase 3 — Spec Migration

| Spec | Change | Effort |
|---|---|---|
| 011-violation-register | Major rewrite. Storage target = Postgres. Page-structure FRs retired; new FRs for schema, transaction boundaries, status transitions. | High |
| 021-violation-register-query-interface | Major simplification. Becomes a real SQL-backed query API/CLI instead of "documented filter conventions on a Confluence page." | High |
| 010-adr-generator | Identifier-assignment FRs simplified (Postgres sequence, no optimistic lock). ADR body publication to Confluence unchanged. | Low |
| 017-remediation-detector | Register reads switch from Confluence page scrape to SQL. Status transitions unchanged. **Also still needs the R-01 fix from prior audit.** | Low |
| 020-architectural-health-reporter | Aggregation source switches to Postgres queries. Output (Confluence page) unchanged. | Low |
| 004-confluence-adr-writer | Unchanged. Still only handles ADR pages, supersession notices, health reports. | None |
| 005-structured-observability-logger | Add new operation types for store writes. | Trivial |
| **(new spec) operational-state-store** | New spec: schema, migration policy, backup/retention, indexes, transaction boundaries. | Medium |
| 019 skills-library-ci-validator | Still required independently of this amendment. | Medium |
| 016 confluence-page-hierarchy-manager | Still required independently of this amendment. | Medium |

Specs 001, 002, 003, 006, 007, 008, 009, 012, 013, 014, 015, 018 are unaffected.

---

## Phase 4 — Sequence of Work (post-ratification only)

1. **Spec authoring & revision.** Author new operational-state-store spec; rewrite 011 and 021; revise 010, 017, 020, 005. Also independently fix the taxonomy/status drift identified in the prior audit.
2. **Schema migration.** Provision Postgres; apply `agent_architect` schema; configure backup and retention policy.
3. **Adapter layer.** Replace Confluence-backed `ViolationRegister` and `ADRIdentifier` implementations with Postgres-backed equivalents behind the existing interfaces.
4. **Decommission.** Retire Confluence violation-register page templates and the page-property counter setup. Document the deprecation in an ADR.
5. **E2E re-validation.** Re-run spec 014 pipeline integration. Confirm 90-second SLA still holds against the new architecture under NFR-006 (20 concurrent) load.

Phase 1 P0 features that are **store-agnostic** are not affected and need no rework: Webhook Gateway (001), Async Queue (002), Skills Loader (003), Confluence ADR Writer (004), Observability (005), Secrets Bootstrap (006).

---

## Risks

| Risk | Mitigation |
|---|---|
| Guild rejects the amendment | This plan is non-load-bearing. R-10/R-11 path remains the fallback. No prior work is invalidated. |
| Postgres becomes a new SPOF for the evaluation pipeline | NFR-002 still applies: routine development is unaffected by agent unavailability. Job queue persists events; a Postgres outage delays but does not lose evaluations. |
| Audit chain split between Postgres + stdout logs | Both are append-only and correlated via `trigger_event.id`. Document the dual-path explicitly in spec 005. |
| 7-year Postgres retention cost | Year-partitioned tables with S3-compatible cold-storage offload after 90 days. Same cost shape as the original log archive plan. |
| Scope creep — register turns into a general-purpose DB | §4.4 enumerates the five permitted record categories exhaustively. Any new category requires a further amendment. |

---

## Open Questions

| ID | Question | Owner |
|---|---|---|
| OQ-AMEND-001 | Which on-prem Postgres team provisions the instance — existing enterprise DBA team or a new dedicated provisioning? | DevOps + Enterprise Architect |
| OQ-AMEND-002 | Is the Operational State Store authoritative for ADR *status*, with the Confluence ADR body as the human artifact? (Recommendation: yes.) | Enterprise Architect |
| OQ-AMEND-003 | Backup RPO/RTO targets for the Operational State Store? | Engineering Manager |
| OQ-AMEND-004 | Does the enterprise DBA team support row-level encryption for `decision_context` and `citation` fields, given §4.3 source-code-content concerns? | Security + DBA |

---

## Decision required

This document is the plan to amend the Constitution and migrate three resolutions. **The next required action is a Guild vote on Amendment CA-001 (Phase 0).** All Phase 1–4 work is held pending ratification.
