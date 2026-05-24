# Memo — Vote Request: Constitution Amendment CA-002

**To:** Enterprise Architecture Guild
**From:** Agent Architect Working Group
**Date:** 2026-05-24
**Re:** Vote on Constitution Amendment CA-002 — AWS-hosted runtime, GitLab as ADR store, Bedrock for Claude, Postgres operational state store
**Reference:** PLAN-AMEND-002
**Supersedes:** Pending memo for CA-001 (absorbed)
**Decision required by:** *[to be set]*

---

## The ask

A Guild vote to amend Constitution §3.1 in four coordinated ways and to add §4.4 (carried forward from CA-001), bringing Agent Architect into a production-grade AWS deployment with **zero public attack surface**.

CA-002 supersedes the pending CA-001 by absorbing its scope. The Guild votes on one amendment, not two.

---

## What is actually changing

Five precise edits to §3.1 and one new §4.4. Nothing else.

### §3.1 — four narrow additions

1. **Knowledge store** — Confluence is replaced by a corp-internal **GitLab repository** as the canonical ADR target. Principle 6 (create-only ADRs) is enforced **server-side** by a pre-receive hook on the ADR repo — stronger than Confluence's create-only-by-convention guarantee.

2. **Secrets** — **AWS Secrets Manager** is added to the approved list (alongside Vault and GitLab CI/CD Secrets). No Anthropic API key in production at all (see point 4).

3. **Runtime** — **AWS ECS Fargate** is approved as a cloud runtime. With one explicit constraint: **internal-only network posture.** No public IPs, no public DNS records, no public TLS endpoints, no NAT Gateway. All ingress is from the corp internal network only (GitLab → webhook ALB, VPN users → dashboard ALB). All egress is to AWS services via VPC endpoints or to corp-internal services (GitLab, JFrog Artifactory) via the existing internal network path.

4. **AI runtime** — **AWS Bedrock** is added as an approved Claude transport. The model family (Anthropic Claude) is unchanged from the Constitution's existing constraint; only the access path changes. IAM-scoped, no API key. Direct Anthropic API remains permitted for local development.

### §4.4 — new section (absorbed from CA-001)

A single dedicated **Postgres operational state store** for five enumerated categories: violation register entries, ADR identifier sequence counters, evaluation run history, override pending state, trigger event audit ledger. ADR bodies still live in GitLab; source code content remains forbidden everywhere (§4.3 unchanged).

### R-11 rewrite

ADR identifier assignment moves from Confluence page-property optimistic-lock to a Postgres sequence. Race-safe, sub-millisecond, no wiki involved.

### Principle 6 restated for GitLab

The create-only guarantee for ADRs is preserved and *strengthened*: branch protection on the ADR repo's `main` + pre-receive hook rejecting any modify/delete under `adrs/**` + nightly audit-ledger diff. Server-side enforcement, not convention. Supersession (R-01) is unchanged — superseding ADRs are new files, originals untouched.

---

## Why we need this

| Today's pain | What changes |
|---|---|
| Violation register modeled on a Confluence structured-table page (R-10), with a P3 spike already scheduled to validate it survives FR-029 query load | Register moves to Postgres in the operational state store; spike retired |
| ADR identifier counter on a Confluence page property with optimistic-lock retries under NFR-006's 20-concurrent target | Postgres sequence; race-safe, single round-trip |
| ADR storage on a wiki — search is weak, immutability is by convention, supersession requires careful Confluence-page discipline | GitLab repo — markdown files, branch protection + pre-receive hook server-side, native git history, native search |
| Anthropic API key as a long-lived secret in production | Bedrock IAM-scoped permission; no key, no rotation, no leakage vector |
| No defined production runtime; Constitution §3.1 names component technologies but leaves cloud posture undefined | ECS Fargate × 3 services, internal-only network, CloudFormation IaC. Concrete and reviewable |
| Dashboard ask blocked because Spec 020 explicitly excludes interactive dashboards | Spec 020-B (new) covers the live dashboard; Spec 020's static report kept for Guild-signed point-in-time artifacts |

---

## Why this is not a slippery slope

CA-002 narrows §3.1's scope, it does not broaden it:

- **§4.4 enumerates exactly five permitted record categories** for the new operational store. Anything else is rejected at the write boundary (FR-OSS-001 of spec 022, already drafted).
- **ADR bodies still live in one named system** (GitLab); the store may hold pointers but never ADR content.
- **Source code content remains forbidden everywhere** (§4.3 unchanged).
- **Anthropic Claude remains the only permitted LLM** (§3.2 unchanged) — Bedrock is a transport, not a new model family.
- **No public attack surface** is added: the new ALBs are `scheme=internal` only. AWS adoption does not introduce internet exposure.
- **Any future category, model family, or external system requires another amendment** — the same gate that exists today.

The Working Group's view: today's Constitution names component technologies (Confluence, Vault) without articulating the deployment posture they assume. CA-002 makes the posture explicit (internal-only AWS) while keeping the principle-level guarantees intact and, in P6's case, strengthening them.

---

## What changes if we vote yes

- 4 specs revise lightly (010, 017, 020, 005); 2 rewrite (011, 021); 1 deprecates (004); 4 new specs land (022, 023, 024, 020b)
- 11 specs untouched
- PLAN-AMEND-001 is absorbed; PLAN-AMEND-002 becomes the master implementation plan
- The Confluence integration is decommissioned (one external dependency removed)
- 7-year audit retention (NFR-004) becomes credible (Postgres + S3 archive)
- Zero public attack surface in the production agent

## What changes if we vote no

- CA-001 returns to standalone consideration (Postgres carve-out only)
- AWS deployment, GitLab cutover, Bedrock adoption, dashboard all blocked
- The MVP remains local-only
- The P3 Confluence query-performance spike runs on schedule
- No prior work is invalidated

## Fallback if CA-002 is too broad for the Guild's appetite

**CA-002a** ships GitLab + AWS + Bedrock without absorbing CA-001's Postgres carve-out. The cost is an interim file-lock-based ADR identifier counter — documented technical debt with a known retirement date. Recommended only if the bundled vote fails.

---

## Mechanic

Per Constitution preamble: two-thirds majority of listed role owners. PLAN-AMEND-002 (and all four new specs in draft) holds Phase 1+ implementation pending this vote. Working-plan with implementation-level detail (cloud-architect checklist, network topology diagrams, CFN stack layout) maintained at `~/.claude/plans/adaptive-whistling-puffin.md`.

---

*Prepared by the Agent Architect Working Group. See PLAN-AMEND-002 for the full plan, Phase 3 spec migration table, and OQ-AMEND-002-01 through OQ-AMEND-002-05 for open operational questions.*
