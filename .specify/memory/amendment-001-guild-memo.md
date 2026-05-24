# Memo — Vote Request: Constitution Amendment CA-001

**To:** Enterprise Architecture Guild
**From:** Agent Architect Working Group
**Date:** 2026-05-19
**Re:** Vote on Constitution Amendment CA-001 — Operational State Store
**Reference:** PLAN-AMEND-001
**Decision required by:** *[to be set]*

---

## The ask

A Guild vote to amend Constitution §3.2 to permit one — and only one — dedicated Operational State Store for machine-readable mutable records, while keeping **Principle 6 and the canonical role of Confluence unchanged**.

---

## What is actually changing

A narrow edit to one line in §3.2 Forbidden Patterns, plus a new §4.4 that **closes** the scope to five enumerated record categories.

**§3.2 today:**
> Direct database writes by the agent to any system other than Confluence — *forbidden*.

**§3.2 amended:**
> Direct database writes by the agent to any persistent store other than (a) Confluence — for ADRs, supersession notices, health reports, and other human-readable institutional artifacts; or (b) the designated Operational State Store — for the five categories defined in §4.4. Writes to any other persistent store remain forbidden.

**§4.4 (new), in full:**

The Operational State Store may hold:

1. Violation Register entries
2. ADR identifier sequence counters
3. Evaluation run history
4. Override pending state
5. Trigger event audit ledger

**And nothing else.** The store may hold ADR identifiers and status pointers but never ADR page bodies. Source code content (§4.3) remains forbidden everywhere.

**Principle 6 is not touched.** ADRs remain create-only in Confluence. The R-01 supersession pattern is unchanged.

---

## Why we need this

Three architectural debts trace directly to the current §3.2 wording. None of them are what §3.2 was protecting against.

| Debt | What it forces today | Cost |
|---|---|---|
| Violation register on a Confluence structured-table page (R-10) | A P3 spike already scheduled to validate whether Confluence can survive FR-029 query load at 12 months × 10 projects | Runway burned on a question that should not exist |
| ADR identifier counter as a Confluence page property with optimistic locking (R-11) | Retry-loop machinery on a wiki page for every concurrent ADR generation under NFR-006's 20-evaluation target | Concurrency depends on wiki-page version semantics |
| Override pending state via 30-second polling of Confluence draft pages (R-13) | Polling loop because no other write path was permitted | Latency floor, wasted reads, no clear deprecation path |

The Working Group's position: forcing operational state into Confluence is fighting the tool. Confluence is the right home for human-readable institutional memory. It is the wrong home for a mutable register that needs to be queried by five filter dimensions at scale.

---

## Why this is not a slippery slope

The Guild's original concern — captured in §3.2 — was a sprawling agent that owns decision data outside its institutional-memory mandate. The amendment defends against that concern explicitly:

- **§4.4 enumerates exactly five permitted categories.** Anything else is rejected at the write boundary by application-layer constraint, not by convention.
- **ADR bodies are explicitly excluded.** Confluence remains the only home for the ADR content itself.
- **Source code content remains forbidden** (§4.3 unchanged).
- **Any future category requires another amendment and another Guild vote.** This is the same gate that exists today.

The spec for the store (`specs/022-operational-state-store/spec.md`) enforces the boundary as a testable requirement (FR-OSS-001 through FR-OSS-004) and includes a scenario (OSS-3) verifying that out-of-category writes are rejected.

---

## What changes if we vote yes

- 3 specs rewrite or simplify (011, 021, plus the new 022)
- 4 specs revise lightly (010, 017, 020, 005)
- 12 specs are not touched
- The P3 spike on Confluence register performance is retired
- 7-year audit retention (NFR-004) becomes credible because the ledger lives in a system designed for it
- NFR-006 concurrency stops depending on wiki-page locking semantics

## What changes if we vote no

- Current architecture proceeds as planned under R-10, R-11, R-13.
- The P3 spike runs; if it fails, we revisit this amendment under sprint pressure rather than now.
- No prior work is invalidated by a no vote.

---

## Mechanic

Per the Constitution preamble: two-thirds majority of listed role owners. PLAN-AMEND-001 holds all Phase 1+ implementation work pending this vote. The new store spec (022) is drafted and is non-binding until ratification.

---

*Prepared by the Agent Architect Working Group. See PLAN-AMEND-001 for the full plan, including the Phase 3 spec-by-spec migration table and OQ-AMEND-001 through OQ-AMEND-004 for open operational questions.*
