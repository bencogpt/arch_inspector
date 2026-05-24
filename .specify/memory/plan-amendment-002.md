# Plan Amendment 002 — AWS Deployment, GitLab as ADR Store, Live Analytics Dashboard

**Document ID:** PLAN-AMEND-002
**Methodology:** Spec Kit `speckit.plan` (amendment)
**Status:** Draft — pending Enterprise Architecture Guild ratification
**Version:** 0.1
**Date:** 2026-05-24
**Supersedes:** PLAN-AMEND-001 (CA-001 — Postgres Operational State Store) is absorbed in full
**Depends On:** Constitution Amendment CA-002 (proposed in Phase 0 below)

---

## Motivation

Three coupled changes move Agent Architect from a local-dev MVP to a production-hosted service:

1. **Deploy to AWS** as a real hosted service in the corp's existing internal-only AWS footprint.
2. **Replace Confluence with a corp-internal GitLab repository** as the canonical ADR store. GitLab is self-managed/Dedicated (confirmed), so Principle 6 (create-only ADRs) is enforceable server-side via a pre-receive hook on the ADR repo.
3. **Add a live analytics dashboard** sourced from the GitLab ADR repo, accessible only from inside the corp network via VPN.

Constitution §3.1 names Confluence as the knowledge store and HashiCorp Vault for secrets. PLAN-AMEND-001 (CA-001) — pending vote — proposes a Postgres operational state store for the violation register and ADR identifier sequence. These four changes (GitLab, AWS, Bedrock, Postgres) are interlocking — none can ship cleanly in isolation. CA-001 is therefore **bundled into CA-002**: the Guild evaluates them as a single architectural pivot rather than four sequential amendments.

The bundling also fixes a real problem in CA-001 alone: GitLab has no equivalent of Confluence's page-property primitive, so R-11's ADR identifier counter has no natural home there. Postgres becomes the race-safe answer, and bundling CA-001 unblocks that.

---

## Phase 0 — Constitution Amendment CA-002

### Change 1: §3.1 Knowledge Store

**Current:** "Atlassian Confluence ... ADR target; REST API v2"

**Replacement:** "Corp-hosted GitLab (self-managed) ... ADR target. ADRs are markdown files in a designated GitLab repository (`agent-architect/adrs`). Confluence is no longer a primary system dependency. Principle 6 enforced server-side via repo branch protection + pre-receive hook + the operational-store audit ledger."

### Change 2: §3.1 Secrets Management

**Current:** "HashiCorp Vault (primary) or GitLab CI/CD Secrets (fallback)"

**Replacement:** "HashiCorp Vault, GitLab CI/CD Secrets, or AWS Secrets Manager — selected per deployment context. AWS Secrets Manager is approved for AWS-hosted deployments."

### Change 3: §3.1 Runtime

**Addition:** "AWS ECS Fargate is approved as the cloud runtime for agent components (gateway, worker, dashboard). Internal-only network posture is required — no public IPs, no public DNS records for any agent service."

### Change 4: §3.1 AI Runtime

**Addition:** "AWS Bedrock is approved as the Claude transport for AWS-hosted deployments. The model family (Anthropic Claude) is unchanged from the Constitution's existing constraint; only the access path changes — IAM-scoped, no API key. Direct Anthropic API remains permitted for local dev."

### Change 5: New §4.4 Operational State Store (from CA-001, absorbed)

A single dedicated persistent store is permitted for mutable operational state. Closed scope: violation register entries; ADR identifier sequence counters; evaluation run history; override pending state; trigger event audit ledger. **No ADR bodies, no source code content, no secrets.**

### Change 6: R-11 Rewrite — ADR Identifier Assignment

ADR identifier format unchanged (`{SPACE_KEY}-ADR-{YYYY}-{SEQ:04d}`). Sequence allocation moves from Confluence page-property optimistic-lock to a Postgres sequence (`nextval('adr_id_seq_YYYY')`) inside the same transaction as evaluation persistence.

### Change 7: Principle 6 Restated in GitLab Terms

The create-only guarantee for ADRs is preserved. Enforcement triad:
1. **Branch protection** on the ADR repo's `main` branch — only the Agent Architect service account can push.
2. **Pre-receive hook** — rejects any commit modifying or deleting a file under `adrs/**`.
3. **Audit ledger** — nightly diff job checks the repo's `adrs/` git history against the operational-store audit ledger; alerts on any non-empty result.

R-01 (supersession pattern) is unchanged — superseding ADRs are new files; original ADRs are never touched. In GitLab terms: a sibling `ADR-NNNN.superseded.md` notice file is added next to the original; the original ADR file itself remains byte-identical.

### Governance gate

Per Constitution preamble, amendment requires two-thirds majority of listed role owners. CA-002 is held pending vote. **No implementation work in Phases 1–4 may begin until ratification.** Memo at `.specify/memory/amendment-002-guild-memo.md`.

---

## Phase 1 — Technical Architecture

### 1.1 AWS Topology

| Concern | Choice |
|---|---|
| Compute | ECS Fargate × 3 services (gateway, worker, dashboard) |
| Webhook ingress | Internal ALB (`scheme=internal`), SG restricted to GitLab internal CIDR |
| Dashboard ingress | Internal ALB (`scheme=internal`), SG restricted to corp VPN CIDR |
| Queue | Amazon SQS Standard (durable; replaces in-memory `asyncio.Queue`) |
| Operational store | RDS Postgres 15 Multi-AZ, t4g.small, encrypted at rest |
| Secrets | AWS Secrets Manager (GitLab token, JFrog pull credential, DB password) |
| AI runtime | AWS Bedrock via `bedrock-runtime` VPC interface endpoint, IAM auth |
| Observability | CloudWatch Logs + Metrics + X-Ray (5% sampling) |
| Image registry | JFrog Artifactory (corp-hosted, internal). **No ECR.** |
| IaC | CloudFormation nested stacks. **No Terraform.** |
| CI/CD | GitLab CI → build → push JFrog → `aws cloudformation deploy` → manual approve |

**Network posture: zero public surface.** No public ALB, no NAT Gateway, no public DNS records, no `0.0.0.0/0` egress in any security group. All worker egress is either to AWS services via VPC interface endpoints or to internal corp services (GitLab, JFrog) via the existing internal network path (Direct Connect / Transit Gateway / peering).

### 1.2 GitLab ADR Publisher

GitLab Files API (`POST /projects/:id/repository/files/:path`) — not local clone — to keep workers stateless per Constitution §4.2. Auth: Project Access Token (`write_repository` scope) in Secrets Manager, token-pool of 3–5 rotated round-robin to stay under the GitLab rate limit.

Repo layout:
```
adrs/
  2026/
    ARCH-ADR-2026-0001.md
    ARCH-ADR-2026-0002.md
    ARCH-ADR-2026-0007.superseded.md  ← supersession notice for ARCH-ADR-2026-0007
    ARCH-ADR-2026-0042.md             ← contains supersedes: ARCH-ADR-2026-0007
```

### 1.3 Live Dashboard

FastAPI service on Fargate behind the internal dashboard ALB. Reads the ADR repo via Files API with an LRU cache keyed on repo HEAD SHA; cache invalidated by ADR-repo `push` webhook. Side-writes a denormalized `adr_index` table to Postgres — upgrade bridge to v0.3 Grafana on top of Postgres without changing the frontend. Frontend is HTMX + Chart.js.

**Two-layer auth:** VPN at the network (no public reachability); GitLab OAuth at the identity (audit trail of which named user accessed which view).

Spec 020 (static periodic Architectural Health Report) is augmented, not retired. Both read from the same data; the report is a Guild-signed point-in-time artifact, the dashboard is the operator surface.

---

## Phase 2 — Resolution Updates

### R-19 — Violation Register Storage *(from CA-001, retained)*

Violation register is persisted in the Operational State Store (Postgres). Confluence is not used for register storage. FR-029 query dimensions served by SQL on indexed columns.

### R-20 — ADR Identifier Assignment *(from CA-001, retained)*

`{SPACE_KEY}-ADR-{YYYY}-{SEQ:04d}` format preserved. Allocation via `UPDATE adr_sequence SET current_seq = current_seq + 1 ... RETURNING current_seq` inside the same transaction as evaluation persistence.

### R-21 — Override Interface *(from CA-001, retained)*

GitLab PR comment protocol unchanged for PR-originated triggers. For SDD-spec / Claude Code triggers, override submitted via authenticated CLI/API call writing directly to the `overrides` table.

### R-22 — Bedrock Transport for Claude *(new)*

Claude evaluation in AWS-hosted environments uses AWS Bedrock via `bedrock-runtime` VPC endpoint with IAM auth (worker task role permission: `bedrock:InvokeModel` on `arn:aws:bedrock:<region>::foundation-model/anthropic.claude-sonnet-4-6-v1:0`). Bedrock model ID format: `anthropic.claude-sonnet-4-6-v1:0`. Direct Anthropic API path (`AGENT_ARCH_EVALUATOR=claude`) retained for local development.

### R-23 — ADR Knowledge Store Migration *(new)*

ADR canonical storage transitions from Confluence to a corp-internal GitLab repository. `HttpConfluencePublisher` is deprecated; `GitLabRepoPublisher` becomes the production implementation. P6 enforced server-side by pre-receive hook on `adrs/**`. Supersession executed via sibling notice file (`ADR-NNNN.superseded.md`), original file is never modified.

### R-24 — Internal-Only Network Posture *(new)*

No agent component exposes a public IP, public DNS record, or public TLS endpoint. All ingress is via internal-scheme ALBs in private subnets. All egress is via VPC endpoints (for AWS services) or the internal corp network path (for GitLab and JFrog). NAT Gateway is not provisioned.

### R-14 — Carries forward, clarified

NFR-004 7-year retention applies to Postgres `trigger_events` and `evaluation_runs` partitions (year-partitioned, cold-storage offload after 90 days) plus the existing structured-log archive (CloudWatch Logs → optional Firehose to long-term S3).

Resolutions R-01 through R-09, R-12, R-15 through R-18 are unchanged.

---

## Phase 3 — Spec Migration

| Spec | Change | Effort |
|---|---|---|
| 011-violation-register | Storage target = Postgres (from R-19, was R-10) | High |
| 021-violation-register-query-interface | Real SQL-backed query API | High |
| 010-adr-generator | Identifier-assignment via Postgres sequence | Low |
| 017-remediation-detector | Register reads switch to SQL | Low |
| 020-architectural-health-reporter | Aggregation source becomes Postgres | Low |
| 004-confluence-adr-writer | **Deprecated** — replaced by 023-gitlab-adr-publisher; keep stub one release then remove | Trivial |
| 005-structured-observability-logger | Add operation types for store + Bedrock + GitLab API writes; ship to CloudWatch Logs | Trivial |
| **(new) 022-operational-state-store** | Already drafted under CA-001; carries forward unchanged | — |
| **(new) 023-gitlab-adr-publisher** | New spec — GitLab Files API write target was previously unspecced | Medium |
| **(new) 024-aws-deployment** | New spec — runtime topology, VPC layout, IAM roles, IaC pattern | Medium |
| **(new) 020b-live-analytics-dashboard** | New spec — augments existing 020; covers live dashboard, VPN-gated ingress, two-layer auth | Medium |

Specs unchanged: 001, 002, 003, 006, 007, 008, 009, 012, 013, 014, 015, 018.

---

## Phase 4 — Sequence of Work (post-ratification only)

**Phase 0 (week 0–2, blocking):** CA-002 draft + Guild vote. Parallel: author specs 023, 024, 020b.

**Phase 1 (week 2–4):** AWS lift on FilesystemPublisher.
- CloudFormation: VPC + internal ALBs + ECS cluster + SQS + Secrets Manager + CloudWatch.
- Container image to JFrog.
- Replace in-memory queue with SQS adapter.
- FilesystemPublisher on EFS-mounted volume (interim — proves runtime independently of storage migration).
- Shippable: webhook works in prod, ADRs land on EFS.

**Phase 2 (week 4–5):** Operational state store.
- RDS Postgres provisioned (Multi-AZ).
- Alembic migrations applied.
- Shadow-mode writes to ADR ID sequence + violation register + audit ledger.
- FilesystemPublisher still active.
- Test gate: 1000-concurrent ADR-ID load test, zero collisions.

**Phase 3 (week 5–7):** GitLab cutover.
- Implement `GitLabRepoPublisher` (Files API).
- Stand up ADR GitLab repo with branch protection + pre-receive hook + push rules.
- Dual-write window 1 week (`AGENT_ARCH_PUBLISHER=both`), nightly diff.
- Flip to `AGENT_ARCH_PUBLISHER=gitlab`.
- Soak 2 weeks, then decommission EFS volume.

**Phase 4 (week 7–9):** Live dashboard.
- Fargate dashboard service behind internal dashboard ALB.
- HTMX frontend, ALB path-routing on `/dashboard`.
- Reads via Files API + cache, side-writes `adr_index` to Postgres.
- GitLab OAuth for user identity.

**Phase 5 (week 10+, optional):** v0.3 BI upgrade. Grafana on `adr_index`. Retire bespoke frontend if Grafana suffices.

AWS lands **before** GitLab cutover — runtime stability is a prerequisite for changing the storage substrate.

---

## Risks

| Risk | Mitigation |
|---|---|
| CA-002 fails Guild vote — entire plan blocks | Pre-circulate draft 2 weeks ahead; fallback CA-002a ships GitLab + AWS without CA-001 (accepts interim file-lock ADR-ID counter) |
| GitLab Files API rate limit (~300 req/min/token) | Token pool 3–5 service accounts, round-robin in publisher, exponential backoff |
| Bedrock p99 latency or quota throttle blows 90 s SLA | 60 s per-request timeout, fallback to `FakeComplianceAssessor` with `degraded=true`, CloudWatch alarm on degraded-rate > 1%, quota increase requested pre-go-live |
| Bedrock model access not granted in chosen region | Validate as a Phase-0 cloud-architect task; cross-region inference profile fallback |
| Pre-receive hook misconfigured at deploy time | Hook config version-controlled; mandatory CI gate asserts hook active *before* flipping `AGENT_ARCH_PUBLISHER=gitlab` |
| Dual-write window data divergence (Phase 3) | Nightly diff job throughout Phase 3; mismatch pages on-call |
| VPN routing to internal dashboard ALB not provisioned | Validate as Phase-0 cloud-architect task; smoke test from VPN laptop before Phase 4 |
| Internal corp network path to GitLab or JFrog unavailable | Required for all worker egress; cloud-architect checklist requires DX/TGW/peering routes provisioned and smoke-tested |
| CloudFormation drift between change-sets | Nightly `cloudformation:DetectStackDrift` schedule; alert on any drift; CI gate blocks deploys when drift detected |

---

## Open Questions

| ID | Question | Default |
|---|---|---|
| OQ-AMEND-002-01 | One shared ADR repo vs per-project repos | One shared repo `agent-architect/adrs`; revisit at v0.3 |
| OQ-AMEND-002-02 | Dashboard auth model | GitLab OAuth (reuse ADR repo membership as ACL) |
| OQ-AMEND-002-03 | Backup RPO/RTO targets for Postgres | RPO 5 min (PITR), RTO 1 hour (cross-AZ failover) |
| OQ-AMEND-002-04 | Field-level encryption for `decision_context` and `citation` | At-rest encryption on Postgres + Secrets Manager assumed sufficient; revisit if corp data classification requires application-layer crypto |
| OQ-AMEND-002-05 | CloudWatch Logs retention vs NFR-004 7-year mandate | CloudWatch Logs 90 days (cost) → Firehose → S3 (7 years) for long-term audit. Postgres operational tables also 7-year retained per R-14 |

---

## Decision Required

This document supersedes PLAN-AMEND-001 (CA-001) by absorbing its content. The next required action is a Guild vote on Amendment CA-002. All Phase 1–4 implementation work is held pending ratification. Working-plan with implementation-level detail is maintained out-of-tree at `~/.claude/plans/adaptive-whistling-puffin.md` (this session's planning artifact).
