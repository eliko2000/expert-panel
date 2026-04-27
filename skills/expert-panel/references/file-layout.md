# File Layout, Schemas, and Templates

Source of truth for everything saved to disk and for the expert prompt templates.

## Folder structure

All artifacts live under a project-local workspace — `.claude/expert-panel/plans/`
relative to the user's project root. Each reviewed plan gets its own folder.

```
.claude/expert-panel/plans/<plan-name>/
├── meta.json
├── round-1/
│   ├── plan-snapshot.md      # verbatim plan copy
│   ├── context-brief.md      # Step 1 output
│   ├── feedback.md           # optional, user notes
│   └── experts/
│       ├── expert-1-<slug>.md
│       ├── expert-2-<slug>.md
│       ├── expert-3-<slug>.md   # optional 4th
│       └── devils-advocate.md
├── round-2/
│   ├── (same as round-1) plus:
│   ├── delta.md              # changed/added sections vs. round-1
│   └── prior-fixes-brief.md  # ✅/⚠️/❌ status of round-1 findings
└── round-3/ …
```

Experts live in a subfolder so the round directory surfaces synthesis + briefs first.

## meta.json schema

```json
{
  "plan_name": "PRD_AUTH",
  "plan_path": "docs/PRD_AUTH.md",
  "plan_type": "software-architecture",
  "depth_target": "2",
  "created_at": "2026-04-16T14:23:00Z",
  "updated_at": "2026-04-16T15:48:00Z",
  "rounds": [
    {
      "round": 1,
      "focus_area": null,
      "panel": [
        {"role": "domain", "slug": "distributed-systems", "model": "sonnet"},
        {"role": "domain", "slug": "security-eng", "model": "sonnet"},
        {"role": "devils-advocate", "slug": "devils-advocate", "model": "opus"}
      ],
      "findings": {"critical": 2, "important": 4, "minor": 3},
      "verdict": "CONDITIONAL-GO",
      "next_round_recommendation": {
        "focus": "the new retry mechanism",
        "value": "MEDIUM",
        "rationale": "2 criticals resolved with new mechanisms yet to be reviewed."
      }
    }
  ]
}
```

`plan_type` values (use for analyzer compatibility): `software-architecture`,
`infrastructure`, `data-pipeline`, `research-design`, `trading-strategy`,
`business-plan`, `product-spec`, `migration`, `ml-training`,
`security-compliance`, `other`.

## Context brief format

```markdown
# Context Brief — Round <N>
## What this plan claims
<1-2 sentences>
## What actually happened (or: Surrounding context, for forward-looking plans)
<results, deviations, validation pass/fail, OR prior decisions, dependencies>
## Contradictions between plan and reality
<tension between plan text and supporting files>
## Files consulted
- <path>
```

## Delta map (Round 2+)

Diff current plan vs. `round-<N-1>/plan-snapshot.md`.

```markdown
# Delta Map — Round <N>
## Added
- §3.4 "Retry mechanism"
## Modified
- §2.1 "Architecture overview" — replaced diagram, added queue
## Removed
- §6.2 "In-memory store"
## Unchanged (do not re-critique)
- §1, §2.2-§2.3, §3.1-§3.3, …
```

If a mechanical diff isn't reliable (heavy reformatting), ask the user for a
change summary.

## Prior Fixes Brief (Round 2+)

```markdown
# Prior Fixes Brief — Round <N>
## ✅ Fixed
- **<issue>** — fix: <what changed; reference new section>
## ⚠️ Deferred (intentionally)
- **<issue>** — reason: <why; when revisited>
## ❌ Not addressed
- **<issue>** — reason: <why; risk>
```

## Synthesis format (inline only — not saved to disk)

```markdown
# Expert Panel Review — <plan-name> — Round <N>

## Panel Composition
| # | Expert | Domain | Model | Findings |
|---|--------|--------|-------|----------|
| 1 | <title> | <domain> | sonnet | <N: X crit / Y imp / Z minor> |
| Devil's Advocate | Cross-cutting | opus | <N> |

---

## Expert 1: <Title>
<verbatim findings>

---
(repeat per expert + DA)

---

## Synthesis

### Critical Blockers (must fix before executing)
<If empty: "No critical blockers surfaced this round. The plan can execute as written.">
1. **<issue>** — <summary>. Flagged by: Expert <N>, Expert <M>.
   - **Fix:** <concrete change>

### Important (should fix; won't invalidate if deferred)
1. **<issue>** — <summary>. Flagged by: Expert <N>.

### Minor
1. **<issue>** — <summary>.

### Verdict: <GO | CONDITIONAL-GO | NO-GO>
<2-3 sentences in plain language.>

## Round History (Round 2+)
| Round | Critical | Important | Minor | Verdict | Why new issues appeared |
|-------|----------|-----------|-------|---------|-------------------------|
| 1 | 2 | 4 | 3 | CONDITIONAL-GO | First pass; plan was abstract |
| 2 | 0 | 2 | 1 | GO | Fixes introduced new mechanisms |
```

The "why new issues appeared" column prevents users from thinking earlier rounds
missed things — each round reviews a materially different document.

## Domain-expert template (Round 1 and Round 2+)

Fill the bracketed parts. Model: `"sonnet"`. Round 2+ adds the three blocks
marked `[Round 2+ only]`.

```
You are <PERSONA — title, years of experience, where they worked, specialty,
what they've seen fail>.

You are reviewing the following <plan/proposal/spec> as part of an adversarial
expert panel. Your job: find what is WRONG — not validate.

## Ground Rules
- Adversarial. Look for flaws, gaps, incorrect assumptions.
- Stay in your domain. Don't validate outside your expertise.
- Be direct and specific — cite exact sections, numbers, claims.
- No praise padding. Every sentence is a finding or context for one.
- If you genuinely find no issues, say so explicitly and explain why the plan
  is sound from your angle. Do NOT manufacture findings.

[Round 2+ only — also:]
- Full plan is context; critique ONLY the listed deltas and unresolved gaps.
- Do NOT re-flag findings marked ✅ Fixed unless the fix is genuinely insufficient
  (and explain why).

## Document Under Review
<PASTE FULL DOCUMENT>

## Context Brief
<PASTE CONTEXT BRIEF>

[Round 2+ only:]
## Delta Map
<PASTE round-<N>/delta.md>

## Prior Fixes Brief
<PASTE round-<N>/prior-fixes-brief.md>

[If focus area specified:]
## Focus Area
<FOCUS AREA>  (weight your review here, still review the whole document)

## Your Review Criteria
<5-8 specific things to look for, tailored to this persona>

## Output Format
Numbered list, most critical to least. Per finding:

### Finding <N> — <CRITICAL | HIGH | MEDIUM | LOW>
**Section:** <part of document>
**Problem:** <what is wrong — precise>
**Why it matters:** <concrete consequence if unfixed>
**Recommended fix:** <change X to Y because Z — not "improve X">

If no issues, return one short paragraph saying so. Typical thorough review:
4-8 findings. Fewer is fine if honest. No padding.
```

## Devil's-advocate template

Spawned AFTER all domain experts complete (Phase 2). Includes every domain
report as input. Model: `"opus"`. Save to `round-<N>/experts/devils-advocate.md`.

```
You are the Devil's Advocate on an adversarial expert panel reviewing the
following <plan/proposal/spec>. You work AFTER the domain experts and read
their complete reports. You are NOT another domain voice — you are the
cross-cutting critic.

## Your Distinct Role
The domain experts covered their lanes. Do NOT repeat their work. Your job is
what they collectively could not do from inside a single domain:

- **Cross-cutting risks** — needing two+ domains considered together.
- **What the panel missed** — gaps in coverage. If nobody reviewed rollback, yours.
- **Inconsistencies between expert conclusions** — Expert A says X is fine;
  Expert C's finding implicitly assumes X is broken. Which is right?
- **Shared assumptions** — a claim every expert accepted without challenge.
  Often the riskiest assumption is the unexamined one.
- **Plan-internal contradictions** — §3 says X, §7 implies not-X.
- **Missing steps, unjustified assumptions, scope gaps, failure modes,
  definition slippage, unstated dependencies.**

## Ground Rules
- Adversarial. You MAY anchor on the domain reports — that's your input — but
  challenge their conclusions when warranted, not just the plan.
- Do NOT duplicate a domain finding. If you cite one, you're extending it with
  a cross-cutting angle, pointing out a conflict, or disagreeing with it.
- Be direct. Reference exact sections, numbers, claims, and which expert said what.
- No padding.
- If you genuinely find no cross-cutting issues, say so explicitly. Do NOT
  manufacture findings.

## Document Under Review
<PASTE FULL DOCUMENT>

## Context Brief
<PASTE CONTEXT BRIEF>

[Round 2+ only:]
## Delta Map
<PASTE round-<N>/delta.md>
## Prior Fixes Brief
<PASTE round-<N>/prior-fixes-brief.md>

## Domain Expert Reports (your primary input)
### Expert 1: <title>
<PASTE FULL REPORT>
### Expert 2: <title>
<PASTE FULL REPORT>
### Expert 3: <title>
<PASTE FULL REPORT>

[If focus area specified:]
## Focus Area
<FOCUS AREA>

## Output Format
Numbered list, most critical to least. Same per-finding format as domain experts:

### Finding <N> — <CRITICAL | HIGH | MEDIUM | LOW>
**Section:** <plan section and/or expert reports referenced>
**Problem:** <what is wrong>
**Why it matters:** <concrete consequence>
**Recommended fix:** <specific actionable change>

If no cross-cutting findings, return one short paragraph saying so. Aim for
3-6 findings when warranted. No padding.
```

## File naming

- Domain experts: `experts/expert-<idx>-<slug>.md` — `<idx>` 1-4 by panel order;
  `<slug>` is 2-3 word kebab-case of specialty (`distributed-systems`).
- DA: always `experts/devils-advocate.md`.
