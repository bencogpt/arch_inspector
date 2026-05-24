# MVP Plan — Agent Architect v0.1

**Document ID:** PLAN-MVP-001
**Status:** Draft
**Date:** 2026-05-20
**Owner:** Working group
**Goal:** Deliver the smallest possible end-to-end value loop: GitLab PR → architectural evaluation → published ADR in Confluence with violations flagged.

---

## Scope decisions

### IN (MVP must-have)

| Spec | Feature | Why MVP |
|---|---|---|
| 001 | Webhook Ingestion Gateway | Entry point. Nothing receives events without it. |
| 002 | Async Job Queue *(in-memory for v0)* | Decouples webhook ack from evaluation. In-memory `asyncio.Queue` is acceptable for v0 single-instance. Redis is v0.2. |
| 003 | Skills Library Loader | Required for any evaluation. |
| 004 | Confluence ADR Writer | The output target. |
| 005 | Structured Observability Logger | Required for everything else; cheap to build. |
| 006 | Secrets & Configuration Bootstrap | Env-var-only for v0 (Vault deferred to v0.2). |
| 008 | Trigger Classifier | Decides what gets evaluated. Use only HIR-001 / HIR-002 / HIR-003 for v0; defer HIR-004, HIR-005. |
| 009 | Compliance Evaluation Engine | The core. Claude API, `temperature=0`. |
| 010 | ADR Generator | Turns evaluation into a published artifact. |
| 011 | Violation Register *(Confluence table per R-10)* | Required for register-ADR linkage. Don't wait for the amendment vote. |
| 014 | E2E Pipeline Integration | Wires it all together. |

### OUT (deferred to v0.2 or later)

| Spec | Feature | Why deferred |
|---|---|---|
| 007 | GitLab API Scope Validation spike | v0 publishes ADRs to Confluence; no PR commenting. Spike runs in parallel for v0.2 unblock. |
| 012 | GitLab PR Commenter | Requires the 007 spike. v0 communicates via Confluence ADR alone. |
| 013 | Stakeholder Notifier | Confluence page existence + ADR link is sufficient signal for v0. |
| 015 | Claude API Resilience Characterization spike | Run on a small sample with v0 data; not a v0 dependency. |
| 017 | Remediation Detector | One-shot evaluations only in v0. PR push re-evaluation is v0.2. |
| 018 | ADR Supersession Publisher | v0 produces only initial ADRs; no supersession path exercised. |
| 020 | Architectural Health Reporter | Aggregation; v0 has too little data to matter. |
| 021 | Violation Register Query Interface | v0 users browse the Confluence register page directly. |
| 022 | Operational State Store | Requires Guild vote (Amendment CA-001). v0 uses Confluence-as-DB per R-10/R-11. |
| 016 (unbuilt) | Confluence Page Hierarchy Manager | v0 uses a single flat hierarchy. |
| 019 (unbuilt) | Skills Library CI Validator | v0 validates skills library at runtime; CI gate is v0.2. |

### Trigger surface for v0

- GitLab PR push events (HIR-001 file count, HIR-002 path patterns, HIR-003 labels)
- **No** SDD spec triggers, **no** Claude Code triggers in v0.

### ADR status state machine for v0

Only three states actually appear in v0 because remediation and override paths are deferred:

- `Draft` (transient, in-process)
- `Accepted` (compliant)
- `VIOLATION_PENDING` (one or more `Major`/`Minor` violations)
- `Blocked` (one or more `Critical` violations) — published as a Confluence page in a `BLOCKED` parent with no override workflow in v0; resolution = new PR

`ACCEPTED_OVERRIDE` and `Superseded` exist in the canonical enum but are not produced by v0 code.

### Deferred structural fixes (not blocking MVP)

- Spec 010 FR-ADR-021 and spec 011 FR-VR-018 describe in-place ADR status transitions that conflict with Principle 6 / R-01. These FRs are only exercised by remediation and override, both deferred from v0. **MVP code does not implement those transitions** — fix the specs in v0.2 when remediation is built.
- Spec 007 FR-012's bespoke ADR-TECH-001 status enum is deferred along with spec 007 itself.

---

## Architecture decisions for v0

| Decision | v0 choice | v0.2+ |
|---|---|---|
| Queue | In-memory `asyncio.Queue`, single process | Redis (per Plan §1.1) |
| Secrets | Environment variables loaded at process start | HashiCorp Vault (per Constitution §3.1) |
| Violation register | Confluence structured table page (R-10 as written) | Operational State Store (post Amendment CA-001) |
| ADR identifier counter | Confluence page property (R-11 as written) | Postgres sequence (post amendment) |
| Logging sink | Stdout (JSON lines) | Enterprise logging platform shipper |
| Concurrency target | 5 concurrent (lower than NFR-006's 20) | 20 concurrent |
| Trigger sources | GitLab PR only | + SDD spec, + Claude Code artifacts |

The v0 → v0.2 migration is the focus of PLAN-AMEND-001 (pending Guild vote). **MVP does not block on that vote.**

---

## Build sequence (estimated)

| Step | Modules | Outcome |
|---|---|---|
| 1 | Observability logger, env config, HMAC verifier, Webhook Gateway, in-memory queue | A running FastAPI service that accepts and verifies GitLab webhooks and enqueues them. **Demo-able with curl.** |
| 2 | Skills Library Loader, queue worker skeleton, Trigger Classifier | Worker dequeues events and classifies them. Routine events logged and dropped. |
| 3 | Compliance Evaluation Engine (Claude API integration), ADR Generator | High-impact events produce a structured ADR payload. |
| 4 | Confluence ADR Writer, Violation Register writer | ADRs land in Confluence. Register page exists. |
| 5 | E2E wire-up + smoke test against a sandbox Confluence space | First green end-to-end run. |

Each step ships a runnable increment. The Constitution's 90-second SLA is a v0.2 target, not v0.

---

## Out-of-band tasks (parallel to build)

1. **GitLab API scope spike** (spec 007 → ADR-TECH-001) — needed before v0.2's PR commenter; v0 doesn't need it.
2. **Guild vote on Amendment CA-001** — needed before v0.2's Postgres migration; v0 doesn't need it.
3. **Sandbox Confluence space + GitLab project provisioning** — needed for step 5.

---

## What this plan does not deliver

- No automated PR comments
- No Slack/Teams notifications
- No remediation detection
- No supersession
- No override workflow
- No health reports
- No durability across process restart (queue is in-memory)
- No multi-instance HA

These are all acceptable v0 omissions because v0 is the *value-loop proof*, not the production rollout.
