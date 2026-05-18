# Project Constitution: Agent Architect

**Version:** 1.0.0
**Status:** Ratified
**Last Updated:** 2025-01-01
**Owner:** Enterprise Architecture Guild

---

## Preamble

This constitution is the supreme governing document for the **Agent Architect** project. All contributors, tools, and automated agents operate under these constraints. No pull request, spec, or ADR may contradict this document without a formal amendment process. This document is immutable during a sprint cycle and requires a two-thirds majority of listed role owners to amend.

---

## 1. Project Purpose

### Problem Statement

Enterprise engineering teams make high-impact architectural and design decisions daily — inside pull requests, spec documents, and AI-assisted coding sessions — with no automated guardrail to validate alignment with enterprise best practices. These decisions calcify into technical debt, compliance violations, and unmaintainable systems before any human reviewer catches them.

### Why This Project Exists

**Agent Architect** exists to close the feedback loop between the moment a high-impact decision is made and the moment it is evaluated against enterprise standards. It acts as an always-on, opinionated architectural reviewer that:

1. **Detects** high-impact decisions in real time from three trigger sources: SDD Specs (BMAD/Spec-kit), GitLab Pull Requests, and Claude Code sessions.
2. **Evaluates** those decisions against a curated, versioned set of enterprise best practices covering API design, architecture style, data modeling, DBMS selection, and search engine selection.
3. **Records** every evaluation as a structured Architecture Decision Record (ADR) written automatically to Atlassian Confluence, creating an auditable institutional memory.
4. **Enforces** enterprise standards by flagging violations explicitly inside the ADR, creating a visible and traceable record of deviation.

### Success Looks Like

- Zero undocumented high-impact architectural decisions in any project consuming this agent.
- ADR generation latency under 90 seconds from trigger to Confluence publication.
- Engineers spend zero manual effort writing ADRs for decisions the agent detects.
- Every violation is traceable from Confluence back to the originating commit, spec, or Claude session.

---

## 2. Core Principles

These principles are non-negotiable. They are encoded into every skill, every prompt, every quality gate, and every review.

### Principle 1: Decisions Are Evidence, Not Opinions

> Every ADR produced by this agent must be grounded in verifiable evidence — the actual spec text, the actual code diff, the actual Claude session context. The agent never fabricates justification.

**Operationally this means:**
- Every ADR field that references a decision must include a verbatim excerpt or a direct link to the source artifact.
- Agent reasoning chains are logged and stored alongside the ADR.
- An ADR without a source citation is invalid and must not be published.

### Principle 2: Enterprise Best Practices Are Versioned, Not Assumed

> The skills library (best practices) is a first-class versioned artifact. The agent always knows which version of the standards it evaluated against.

**Operationally this means:**
- Every ADR includes the `skills-library-version` at the time of evaluation.
- Best practice updates require a semantic version bump and a migration review.
- The agent pins to a major version of the skills library per environment (dev/staging/prod).

### Principle 3: Violations Are First-Class Citizens

> A violation is not a warning — it is a blocking annotation on the ADR that demands a human resolution record before the ADR is marked `ACCEPTED`.

**Operationally this means:**
- ADRs with violations are published in status `VIOLATION_PENDING` and cannot transition to `ACCEPTED` without a recorded human justification in Confluence.
- Violations are categorized as `CRITICAL`, `MAJOR`, or `MINOR` using the defined violation taxonomy.
- A `CRITICAL` violation triggers a GitLab comment on the originating PR blocking merge.

### Principle 4: The Agent Is a Recorder, Not an Approver

> Agent Architect documents and flags. It does not approve, reject, merge, or override human decisions. Humans own outcomes; the agent owns the audit trail.

**Operationally this means:**
- The agent has read-only access to GitLab repositories (no merge, no commit, no label mutation except via designated webhook events).
- The agent writes to Confluence; it does not modify source code.
- Agent-generated GitLab comments are clearly labeled `[Agent Architect — Review]` and are advisory by default unless a `CRITICAL` violation invokes the blocking rule.

### Principle 5: Triggers Are Explicit, Not Fuzzy

> The agent activates on precisely defined trigger conditions. Ambiguous triggers are rejected, not guessed.

**Operationally this means:**
- Trigger classification logic is rule-based with deterministic thresholds (e.g., "PR modifies > 3 service boundaries" or "Spec contains `decision-type: architectural`").
- When trigger ambiguity is detected, the agent emits a `TRIGGER_AMBIGUOUS` event and requests human classification via a GitLab comment — it does not proceed with evaluation.
- Trigger rules are documented, versioned, and testable.

### Principle 6: ADRs Are Written Once, Amended Formally

> An ADR published to Confluence is immutable. Changes to a decision require a new ADR that supersedes the original, not an in-place edit.

**Operationally this means:**
- The Confluence publisher uses create-only operations on ADR pages, never edit operations.
- Supersession is expressed via a `supersedes: [ADR-ID]` field and a back-link on the original ADR page.
- Confluence page history is not a substitute for a formal amendment ADR.

### Principle 7: Observability Is Non-Negotiable

> Every agent invocation, decision, skill evaluation, and Confluence write is logged with full context. The agent's reasoning is never a black box.

**Operationally this means:**
- All agent operations emit structured logs (JSON) to the designated logging sink.
- Reasoning chain summaries are stored as a child page or attachment on every ADR in Confluence.
- A dashboard of agent activity (trigger volume, ADR count, violation rate) is maintained and reviewed weekly.

---

## 3. Technology Constraints

### 3.1 Approved Technology Stack

| Layer | Approved Technology | Version Constraint | Notes |
|---|---|---|---|
| AI Runtime | Claude (Anthropic) | Claude 3.5 Sonnet or later | Claude Code environment; no other LLM providers |
| Trigger Source 1 | SDD Spec-kit / BMAD | Current stable | Spec files must conform to Spec-kit schema |
| Trigger Source 2 | GitLab | GitLab 16.x+ | Self-hosted or GitLab SaaS; GitLab CI/CD webhooks |
| Trigger Source 3 | Claude Code | Current stable | Session hooks via Claude Code extension API |
| Knowledge Store | Atlassian Confluence | Cloud or DC 8.x+ | ADR target; REST API v2 |
| Skills Library Format | YAML + JSON Schema | Draft-07 or later | Versioned in Git under `/skills` directory |
| Configuration | YAML | — | No environment-specific secrets in YAML; use vault |
| Secrets Management | HashiCorp Vault or GitLab CI/CD Secrets | — | No secrets in source code, ever |
| Logging | Structured JSON logs | — | Shipped to enterprise logging platform |

### 3.2 Forbidden Patterns

The following are absolutely prohibited and constitute a `CRITICAL` violation if detected:

```
FORBIDDEN:
- Use of any LLM other than Claude for evaluation logic
- Direct database writes by the agent to any system other than Confluence
- Storing API keys, tokens, or credentials in any Git-tracked file
- Evaluating a decision without a deterministic trigger source record
- Generating ADRs with fabricated citations or inferred source quotes
- Bypassing the skills library to hardcode best-practice rules inline
- Using Confluence edit operations on published ADRs (create-only policy)
- Agent-initiated PR merges, branch deletions, or code commits
- Synchronous blocking calls that hold a GitLab webhook open > 30 seconds
  (use async job queues; respond to webhooks immediately)
```

### 3.3 Language and Runtime Requirements

- **Primary Language:** Python 3.11+ (for agent orchestration, skill evaluation engine, and Confluence publisher)
- **Spec/Config DSL:** YAML (human-readable, Git-diffable)
- **ADR Template Format:** Markdown rendered to Confluence via Confluence Markdown macro or Confluence wiki markup converter
- **No dynamic code execution:** The agent must not execute `eval()`, `exec()`, or dynamically imported untrusted modules at runtime

### 3.4 Integration Protocol Requirements

- All external API calls use HTTPS with TLS 1.2+
- GitLab integration uses Project Access Tokens with minimum required scopes (`read_api`, `read_repository`)
- Confluence integration uses a dedicated Service Account (never personal credentials)
- All webhook payloads are validated with HMAC signature verification before processing

---

## 4. Architecture Boundaries

### 4.1 System Context Diagram (Textual)

```
┌─────────────────────────────────────────────────────────────────┐
│                        TRIGGER ZONE                             │
│  [SDD Spec-kit/BMAD] → [GitLab PR] → [Claude Code Session]    │
└─────────────────────┬───────────────────────────────────────────┘
                      │ Trigger Event (structured payload)
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AGENT ARCHITECT CORE                         │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Trigger    │  │  Evaluation  │  │   ADR Generator      │  │
│  │  Classifier │→ │  Engine      │→ │   (Template Engine)  │  │
│  └─────────────┘  │  (Skills     │  └──────────┬───────────┘  │
│                   │   Library)   │             │               │
│                   └──────────────┘             │               │
└───────────────────────────────────────────────┼───────────────┘
                                                 │ ADR Payload
              ┌──────────────────────────────────┼──────────────┐
              │         OUTPUT ZONE              │              │
              │  ┌───────────────┐  ┌────────────▼───────────┐ │
              │  │ GitLab        │  │ Confluence ADR Writer  │ │
              │  │ Comment       │  │ (create-only, REST v2) │ │
              │  │ (advisory /   │  └────────────────────────┘ │
              │  │  blocking)    │                              │
              │  └───────────────┘                              │
              └─────────────────────────────────────────────────┘
```

### 4.2 Mandatory Architectural Patterns

| Pattern | Requirement | Rationale |
|---|---|---|
| Event-Driven Trigger Ingestion | All triggers enter via an async event queue | Decouples webhook response from evaluation latency |
| Stateless Evaluation Engine | Each evaluation is fully self-contained; no shared mutable state between evaluations | Enables horizontal scaling and reproducibility |
| Skills Library as External Config | Best practices loaded from versioned YAML at runtime, not hardcoded | Allows practice updates without code deployments |
| Idempotent ADR Publishing | Re-running the same evaluation produces the same ADR; duplicate ADRs are detected and skipped | Prevents Confluence pollution on retries |
| Separation of Trigger, Evaluate, and Publish | These are three independent, independently testable modules | Prevents coupling and enables unit testing of each stage |

### 4.3 What Must Never Cross System Boundaries

```
BOUNDARY RULES:
1. Source code content from GitLab PRs must NEVER be stored
   permanently anywhere — it is processed in-memory only.
   Only the ADR (the evaluated decision) is persisted.

2. Confluence credentials must NEVER appear in agent logs,
   GitLab comments, or ADR content