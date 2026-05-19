# Feature Specification: GitLab PR Commenter

**Document ID:** SPEC-AGENT-ARCH-003
**Feature:** GitLab PR Commenter
**Parent PRD:** PRD-AGENT-ARCH-001
**Status:** Draft
**Version:** 1.0
**Methodology:** Spec Kit `speckit.specify`

---

## Overview

### Context & Problem Being Solved

When Agent Architect evaluates a high-impact pull request and detects architectural violations, the evaluation result currently lives only inside the agent's internal records and the generated ADR. Developers and reviewers working inside GitLab have no visibility into the violation at the point where they can act on it — the PR itself.

The gap: a developer merging or reviewing a PR must navigate to Confluence to discover whether the agent found problems. Most will not. Violations that should trigger remediation before merge instead become embedded decisions documented only after the fact.

The GitLab PR Commenter closes this gap by delivering the agent's evaluation directly onto the originating pull request as a structured, labeled comment — visible to every reviewer, tied to the diff, and, when the violation warrants it, capable of blocking the merge until a human resolves it.

### Why This Feature Matters Now

Two forces converge to make this urgent:

1. **Developer attention is anchored in GitLab.** The PR is where code review happens, where merge decisions are made, and where the cost of a correction is lowest. Feedback delivered anywhere else arrives too late or not at all.

2. **The constitution mandates it.** The project constitution establishes that `CRITICAL` violations must invoke a GitLab merge-blocking comment and that all agent comments are labeled `[Agent Architect — Review]` with a deterministic, machine-parseable format. This feature is the only mechanism that fulfills that mandate.

Without this feature, the agent's violation detection capability produces governance records that no one reads in time to act. With it, violation awareness is embedded at the exact moment a human is deciding whether to merge.

---

## Functional Requirements

### Comment Delivery

**FR-001** — The system shall post a comment on the originating GitLab pull request for every high-impact PR evaluation that produces a completed compliance assessment.

**FR-002** — Every comment posted by the system shall carry the label `[Agent Architect — Review]` as the first line of the comment body, verbatim and unmodified.

**FR-003** — Every comment shall include a machine-parseable structured header block containing: the ADR identifier, the evaluation timestamp, the skills library version used, and the overall compliance outcome (COMPLIANT / VIOLATION_PENDING / BLOCKED).

**FR-004** — A compliant evaluation shall produce a single advisory comment confirming compliance, naming the evaluated practice domains, and providing a direct link to the published ADR in Confluence.

**FR-005** — An evaluation producing one or more violations shall produce a comment that lists each violation with: the violated practice name, the domain, the severity level, a plain-language description of the deviation, and the ADR link.

**FR-006** — The comment format shall be identical in structure for all severity levels; severity is expressed as a labeled field within the comment, not through structural differences between comment types.

**FR-007** — When multiple violations are detected in a single evaluation, all violations shall appear in a single comment, not one comment per violation.

**FR-008** — The system shall not post duplicate comments on the same PR for the same evaluation event. If a comment for a given ADR identifier already exists on the PR, the system shall update the existing comment rather than create a new one.

### Merge-Blocking Behavior

**FR-009** — When an evaluation produces one or more `CRITICAL` violations, the system shall post a merge-blocking comment that sets the PR's merge status to blocked via the designated blocking mechanism available in the connected GitLab instance.

**FR-010** — The merge-blocking comment shall include an explicit, human-readable statement that the PR is blocked, the reason (naming the specific critical violation), and the action required to unblock (remediation or architect override with recorded justification).

**FR-011** — `MAJOR` and `ADVISORY` violations shall produce advisory comments that do not block the merge. The advisory status shall be explicitly stated within the comment.

**FR-012** — When a `CRITICAL` violation block is overridden by an authorized architect (per FR-025 of the PRD), the system shall update the blocking comment to reflect the override, recording the overriding authority and timestamp within the comment body, and shall remove the merge block.

**FR-013** — When a violation is remediated and the ADR status updates to `Accepted`, the system shall update the original violation comment to reflect the remediation with a timestamp, and shall remove any active merge block.

### Comment Content Standards

**FR-014** — The plain-language deviation description for each violation shall be derived directly from the evaluation output and shall reference a verbatim excerpt or a precise pointer to the location in the PR diff where the violation was detected.

**FR-015** — The comment shall never include fabricated, inferred, or paraphrased source citations. If a source excerpt cannot be reliably extracted, the comment shall state the violation with a reference to the ADR for full detail rather than generating a citation.

**FR-016** — All comments shall include a link to the agent's reasoning chain log for that evaluation, satisfying the observability requirement that agent reasoning is never a black box.

**FR-017** — Comments shall include the version of the skills library that produced the evaluation, so that a reviewer disputing the finding can verify which version of the standards was applied.

### Trigger and Lifecycle Alignment

**FR-018** — The system shall post the evaluation comment within the configured latency window after the high-impact trigger event is received (target: before a typical synchronous code review cycle begins).

**FR-019** — The system shall not post a comment on PRs classified as routine (non-high-impact). Routine PR events are logged internally only.

**FR-020** — When Confluence publication of the ADR fails (per PRD FR-023), the system shall still post the evaluation comment on the PR with a notice that the ADR link will be updated once publication succeeds. The comment shall not be withheld pending successful Confluence publication.

**FR-021** — When a PR is updated with a new commit after an evaluation comment has been posted, the system shall re-evaluate the PR and update the comment to reflect the new compliance state, preserving the history of prior evaluation outcomes within the same comment.

### Access and Authorization

**FR-022** — The system shall use read-only access to GitLab repository content (diff, description, metadata) for evaluation input. Comment posting and merge status changes are the only write operations the system performs on GitLab.

**FR-023** — The system shall validate that the GitLab access token in use carries the required scope before attempting to post a comment or set a merge status. If the scope is insufficient, the system shall emit an internal alert and log the failure without exposing credential details.

**FR-024** — The GitLab access token used by the system shall belong to a dedicated service account, not a personal user account.

---

## User Stories

### Epic: Violation Visibility at the Point of Decision

**US-PC-001** *(P1)*
As **Jordan (Senior Developer)**, I want the agent's architectural evaluation to appear as a comment on my PR so that I discover violations immediately, within the tool I am already using, rather than having to navigate to Confluence.

**US-PC-002** *(P1)*
As **Jordan (Senior Developer)**, I want to know exactly which part of my PR triggered a violation and what practice was violated so that I can understand what needs to change without interpreting a generic warning.

**US-PC-003** *(P1)*
As **Alex (Enterprise Architect)**, I want `CRITICAL` violations to block PR merge automatically so that no critical non-compliance can be merged without my explicit awareness and recorded justification.

**US-PC-004** *(P1)*
As **Taylor (Technical Auditor)**, I want every agent comment on a PR to include a direct link to the ADR and the skills library version so that I can trace any architectural decision from the PR timeline back to the governance record in a single click.

**US-PC-005** *(P2)*
As **Sam (Engineering Manager)**, I want `MAJOR` and `ADVISORY` violations to appear as advisory comments without blocking merge so that my team's delivery is not stalled by non-critical findings while still having full visibility into them.

**US-PC-006** *(P2)*
As **Jordan (Senior Developer)**, I want the merge block to be lifted automatically when I remediate the critical violation so that I do not need to manually request an unblock after addressing the issue.

**US-PC-007** *(P2)*
As **Alex (Enterprise Architect)**, I want to override a merge block with a recorded justification that appears in the PR comment so that the decision to accept a critical violation is fully visible to everyone reviewing the PR, not just in a separate system.

**US-PC-008** *(P2)*
As **Jordan (Senior Developer)**, I want the comment to update when I push new commits that address a violation so that the comment always reflects the current state of the PR and does not show stale findings.

**US-PC-009** *(P3)*
As **Morgan (DevOps Engineer)**, I want the agent to post comments only when the required GitLab scope is confirmed available so that the CI/CD pipeline does not fail silently due to a missing token scope.

**US-PC-010** *(P3)*
As **Jordan (Senior Developer)**, I want compliant PRs to receive a confirming advisory comment so that I know the agent evaluated my PR and found no issues, rather than wondering whether the agent ran at all.

---

## User Scenarios & Acceptance Criteria

### Scenario PC-1: Compliant PR Receives Confirmation Comment

**Story Reference:** US-PC-001, US-PC-010

> **Given** a PR is submitted, classified as high-impact, and the agent's evaluation finds no violations
> **When** the evaluation completes
> **Then** a single comment labeled `[Agent Architect — Review]` appears on the PR, states that the evaluation found the decision compliant, names the evaluated domains, includes the ADR link, and includes the skills library version used.

**Verification:**
- Comment is present on the PR within the configured latency window
- First line of comment is exactly `[Agent Architect — Review]`
- Comment body names each evaluated practice domain
- Comment contains a working link to the published ADR in Confluence
- Comment includes the skills library version
- PR merge status is not affected
- No second comment is created for the same evaluation

---

### Scenario PC-2: Major Violation Produces Non-Blocking Advisory Comment

**Story Reference:** US-PC-001, US-PC-002, US-PC-005

> **Given** a PR introduces a synchronous coupling pattern that violates the enterprise event-driven architecture standard, classified as a `MAJOR` violation
> **When** the evaluation completes
> **Then** a single advisory comment labeled `[Agent Architect — Review]` appears on the PR, lists the violation with practice name ("Event-Driven Architecture — Service Coupling"), domain ("Architecture Style"), severity ("MAJOR"), and a plain-language deviation description referencing the specific location in the diff. The comment states it is advisory (merge not blocked). The ADR link and skills library version are present.

**Verification:**
- Comment is present on the PR within the configured latency window
- Comment explicitly states the violation will not block the merge
- Deviation description references a specific location or excerpt from the PR rather than a generic statement
- PR merge status is not changed to blocked
- Violation appears in the violation register with status "Open"
- ADR link in comment resolves to the correct Confluence page

---

### Scenario PC-3: Critical Violation Blocks Merge

**Story Reference:** US-PC-003, US-PC-004

> **Given** a PR includes a data model storing PII in a non-approved, non-encrypted configuration, classified as a `CRITICAL` violation
> **When** the evaluation completes
> **Then** a merge-blocking comment labeled `[Agent Architect — Review]` is posted on the PR, the comment explicitly states the PR is blocked, names the critical violation, states the required action to unblock, and the PR's merge button is disabled.

**Verification:**
- Comment is present on the PR within the configured latency window
- Comment contains a human-readable block statement with the specific violation name
- Comment states explicitly what action unblocks the PR (remediate or architect override with justification)
- GitLab PR merge status reflects blocked
- Alex and Sam receive a notification of the block (per PRD FR-024)
- ADR status is "Blocked" and visible via the comment's ADR link

---

### Scenario PC-4: Architect Overrides Critical Block

**Story Reference:** US-PC-007

> **Given** a PR is blocked due to a `CRITICAL` violation and Alex submits an override with a written justification
> **When** the override is recorded by the system
> **Then** the existing blocking comment on the PR is updated to reflect the override, the update includes Alex's identity, the timestamp of the override, and the verbatim justification text. The merge block is removed. The ADR in Confluence updates to "Accepted with Violations."

**Verification:**
- The original comment is updated (not a new comment posted)
- Updated comment contains override metadata: who, when, justification text
- PR merge status changes from blocked to unblocked
- ADR link in the comment resolves to the updated Confluence page
- Violation register reflects "Overridden" status

---

### Scenario PC-5: Developer Remediates Critical Violation via New Commit

**Story Reference:** US-PC-006, US-PC-008

> **Given** a PR has an active merge block due to a `CRITICAL` violation and a blocking comment is present
> **When** the developer pushes a new commit that resolves the violation and the agent re-evaluates the updated PR
> **Then** the agent updates the existing comment to reflect the remediation with a timestamp, removes the merge block, and updates the ADR status to "Accepted."

**Verification:**
- The original comment is updated, not replaced with a new comment
- Updated comment shows the prior violation as "Remediated" with timestamp
- PR merge status changes from blocked to unblocked
- ADR in Confluence reflects "Accepted" status
- Violation register entry status is "Resolved"
- Stakeholder notification confirms remediation (per PRD FR-022)

---

### Scenario PC-6: Comment Updates When New Commits Push After Advisory Violation

**Story Reference:** US-PC-008

> **Given** a PR has an advisory comment for a `MAJOR` violation and the developer pushes new commits
> **When** the agent re-evaluates the updated PR
> **Then** the agent updates the existing comment to reflect the new compliance state (whether resolved or still violating), appending the new evaluation result with its timestamp while preserving the prior evaluation outcome for traceability.

**Verification:**
- Single comment on the PR; no duplicate comment created
- Comment body shows both the prior evaluation outcome (with timestamp) and the updated evaluation outcome (with timestamp)
- If the violation is resolved, comment reflects "Remediated"
- ADR link is updated to reflect the current ADR state

---

### Scenario PC-7: ADR Confluence Publication Fails — Comment Still Posted

**Story Reference:** FR-020

> **Given** the agent has completed evaluation and generated an ADR but Confluence is unavailable
> **When** the agent attempts to post the evaluation comment
> **Then** the comment is posted to the PR immediately with all evaluation content and a notice that the ADR link will be populated once Confluence publication succeeds. Once Confluence publishes successfully, the comment is updated with the live ADR link.

**Verification:**
- Comment appears on the PR within the configured latency window despite Confluence failure
- Comment explicitly states the ADR link is pending publication
- Comment is updated with the live ADR link once Confluence publication succeeds
- No duplicate comment is created upon Confluence recovery

---

### Scenario PC-8: Routine PR Receives No Comment

**Story Reference:** US-PC-001 (negative path)

> **Given** a PR modifies only unit test files and documentation comments, classified as routine
> **When** the agent processes the event
> **Then** no comment is posted to the PR. The event is logged internally with classification "Routine — No Action."

**Verification:**
- Zero comments from the agent appear on the PR
- Internal event log records the PR with classification "Routine — No Action"
- PR merge status is unaffected

---

### Scenario PC-9: Insufficient Token Scope Detected Before Comment Attempt

**Story Reference:** US-PC-009

> **Given** the agent's GitLab access token does not carry the required scope to post comments or set merge status
> **When** the agent attempts to deliver a comment after completing an evaluation
> **Then** the agent does not attempt to post the comment, emits an internal alert, logs the scope failure with the PR identifier and timestamp, and notifies the designated infrastructure owner. No sensitive credential details appear in any log or notification.

**Verification:**
- No comment appears on the PR
- Internal alert is emitted and logged within the configured alert window
- Log entry identifies the PR and the nature of the failure (scope insufficient) without exposing token values
- Designated infrastructure owner (Morgan) is notified
- The evaluation result is preserved internally for retry once scope is corrected

---

### Scenario PC-10: Multiple Violations in One Evaluation

**Story Reference:** FR-007

> **Given** a PR evaluation finds both a `MAJOR` API design violation and an `ADVISORY` data modeling observation
> **When** the comment is posted
> **Then** a single comment lists both findings, each with their own practice name, domain, severity, and deviation description. The comment is advisory overall (no merge block) because no `CRITICAL` violation is present.

**Verification:**
- Single comment contains both violation entries
- Each violation entry is individually labeled with severity
- No merge block is set
- ADR link covers both violations in one record

---

## Success Criteria

### Delivery Speed

| Metric | Target |
|---|---|
| Time from high-impact PR trigger to evaluation comment appearing on PR | ≤ 90 seconds (constitution target) |
| Time from architect override submission to merge block removal and comment update | ≤ 60 seconds |
| Time from remediation commit to comment update and block removal | ≤ 90 seconds |

### Coverage and Accuracy

| Metric | Target |
|---|---|
| Percentage of high-impact PRs with an evaluation comment before first human code review begins | ≥ 95% |
| Percentage of `CRITICAL` violations that result in a merge block within the latency window | 100% |
| Rate of duplicate comments posted for the same evaluation event | 0% |
| Rate of comments posted on routine (non-high-impact) PRs | 0% |

### Content Quality

| Metric | Target |
|---|---|
| Percentage of violation comments that include a specific diff location or source reference (not generic) | ≥ 90% |
| Percentage of comments that include a working ADR link at time of posting (or an explicit pending notice) | 100% |
| Reviewer-reported comment clarity score (survey: "The agent comment gave me enough information to act") | ≥ 4/5 |

### Governance and Traceability

| Metric | Target |
|---|---|
| `CRITICAL` violations merged without a recorded block, override, or remediation | 0 |
| Percentage of blocked PRs where developers can identify the required resolution action from the comment alone (without navigating to Confluence) | ≥ 85% |
| ADR link accuracy: comment links resolve to the correct Confluence ADR page | 100% |

---

## Assumptions

| ID | Assumption | Impact if Wrong |
|---|---|---|
| A-PC-01 | The connected GitLab instance supports discussion-level merge request comments with the ability to set merge status (e.g., via GitLab approval rules or external status checks) | If merge-blocking via comment is not supported, `CRITICAL` violation blocking requires an alternative mechanism — scope expands |
| A-PC-02 | The `write_discussions` scope on the GitLab service account token is sufficient to both post comments and update/resolve existing comments on merge requests | If update operations require a different or elevated scope, the comment lifecycle management model must be revised |
| A-PC-03 | A single evaluation of a PR version produces one comment; subsequent commits to the same PR trigger a re-evaluation that updates the existing comment rather than creating parallel comment threads | If GitLab's comment model makes update detection unreliable, the deduplication strategy becomes more complex |
| A-PC-04 | The machine-parseable header block uses a structured marker format (e.g., an HTML comment block or a clearly delimited section) that survives Markdown rendering in GitLab and remains parseable by automated tools | If GitLab strips or transforms the structured markers during rendering, the machine-parseable requirement cannot be met without format adjustment |
| A-PC-05 | The architect override action is performed through a defined interface (e.g., a specific GitLab comment command or an agent UI action) that the agent can detect as the override trigger | If overrides are communicated through unstructured channels, the agent cannot reliably detect and process them |
| A-PC-06 | Merge-blocking for `CRITICAL` violations uses GitLab's external status check or approval-required mechanism, not a hard block on the GitLab server itself — authorized architects retain the physical ability to force-merge with elevated permissions | Prevents the agent from becoming an absolute hard gate that no human can bypass in a genuine emergency |

---

## Out of Scope

The following are explicitly excluded from this feature:

1. **Inline diff comments** — The agent posts PR-level discussion comments, not line-by-line annotations on specific diff hunks. Pinning violations to exact line numbers within the diff is a future enhancement.
2. **Comment threading / replies** — The agent does not respond to replies on its own comments. Reply parsing and conversational interaction within PR comments are not in scope.
3. **GitLab label mutation** — The agent does not add, remove, or modify GitLab labels on PRs as a side effect of evaluation. Label-based workflows are a separate feature concern.
4. **PR description modification** — The agent posts comments only; it does not edit the PR description or title.
5. **Comment posting on non-PR GitLab artifacts** — Issues, epics, and commit comments are not targets for this feature. Only merge request discussions are in scope.
6. **Automatic remediation suggestions** — The agent identifies and describes violations; it does not suggest specific code changes or generate fix proposals within the comment.
7. **Non-GitLab VCS platforms** — GitHub, Bitbucket, and Azure DevOps PR comment delivery are out of scope (per PRD Out of Scope item 4).
8. **Comment-driven commands beyond override** — Triggering re-evaluations, querying the violation register, or other command interactions via PR comment syntax are not in scope for this feature.
9. **Notification deduplication across channels** — If both a GitLab comment and a separate stakeholder notification are sent for the same violation event, de-duplicating those two channels is not this feature's responsibility.

---

## Open Questions

| ID | Question | Decision Impact | Owner |
|---|---|---|---|
| OQ-PC-001 | Which specific GitLab merge-blocking mechanism is available and approved in the enterprise GitLab instance — external status checks, required approvals, or push rules? The answer determines the exact merge-blocking implementation path and whether the agent can programmatically lift the block upon remediation or override without elevated permissions. **[NEEDS CLARIFICATION]** | High — determines whether `CRITICAL` block-and-unblock is fully automatable or requires a human administrative action in GitLab | Enterprise Architect + DevOps Engineer (Morgan) |
| OQ-PC-002 | Is the architect override action expected to be triggered via a specific GitLab comment command (e.g., `/agent-override justification: <text>`) or through an external agent management interface? The answer determines how the agent detects and authenticates override events, and whether GitLab comment parsing is required. **[NEEDS CLARIFICATION]** | High — if overrides come via PR comment commands, the agent requires comment-reading and command-parsing capability not currently specified | Enterprise Architect (Alex) + Product Owner |
| OQ-PC-003 | What is the maximum acceptable latency between a `CRITICAL` violation detection and the merge block being active on the PR? If merge blocking must be instantaneous (blocking the webhook response), the async queue architecture described in the constitution may need an exception for this specific action. **[NEEDS CLARIFICATION]** | Medium — affects whether `CRITICAL` blocking can use the standard async evaluation queue or requires a synchronous fast-path | Enterprise Architect + Engineering Manager (Sam) |