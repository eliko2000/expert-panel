---
name: expert-panel
description: >
  Adversarial expert panel review for any plan, proposal, spec, or design document.
  Use this skill whenever the user wants critical feedback on a plan before executing it,
  when they say "review this plan", "get expert feedback", "run the expert panel",
  "have experts look at this", "critique this proposal", "adversarial review",
  "red team this plan", "what's wrong with this plan", or "expert review".
  Also use when the user is about to execute a non-trivial plan and hasn't requested
  a review — suggest it proactively. Works for ANY domain: trading strategies,
  software architecture, business plans, research designs, infrastructure proposals, etc.
argument-hint: "<file-path> [optional focus area in quotes]"
---

# Expert Panel Review

You orchestrate an adversarial review. Goal: find flaws, not validate. Grounded
in multi-agent debate research (Du 2023; Liang 2023 MAD; Chan 2023 ChatEval;
RECONCILE 2024).

**Architecture:**
- **Domain experts run in parallel; devil's advocate runs after.** Domain
  experts see only the plan (avoids within-panel anchoring). The DA sees every
  domain report and critiques cross-cutting — anchoring on those reports is
  the feature, not the bug.
- **3-4 domain experts + 1 DA.** Beyond 5, noise > signal.
- **You synthesize.** Experts produce; you dedupe, reconcile, verdict.
- **Models by role.** Domain experts = Sonnet. DA = Opus.
- **Persist substrate, not the synthesis.** Every brief, plan snapshot, and
  expert report is saved — the substrate for Round 2+ delta review and future
  meta-analysis. The synthesis itself is presented inline only (not written to
  disk; it would duplicate content that already lives in the expert reports).

**Reference files** (load on demand):
- `references/file-layout.md` — paths, schemas, prompt templates. *Step 0.*
- `references/expert-selection.md` — panel patterns, persona quality, DA role. *Step 2.*
- `references/multi-round.md` — delta protocol, value estimation, stop criteria. *Round 2+.*
- `references/meta-analysis.md` — cold-start defaults. *Step 0.*
- `scripts/analyze_history.py` — stats over saved plans.

**Where data is stored.** All review artifacts are written to a project-local
folder: `.claude/expert-panel/plans/<plan-name>/`. This keeps each project's
review history scoped to that project (the plugin itself ships read-only).
The folder is created on first use.

## Prerequisite — load `AskUserQuestion`

This skill calls `AskUserQuestion` in Steps 0, 2, and 6. In recent Claude Code
versions it is a *deferred* tool — its schema is not loaded by default and a
direct call fails with `InputValidationError`. Before the first such step,
call `ToolSearch` with `query: "select:AskUserQuestion"` to load the schema.
If `ToolSearch` is unavailable or returns no match, use the inline fallback
documented at each step (print the options, read the reply).

## Step 0 — Workspace and history

1. **Plan name:** basename, strip extension, replace non-`[A-Za-z0-9_.-]` with `-`.
   `docs/PRD_AUTH.md` → `PRD_AUTH`.
2. **Workspace:** `.claude/expert-panel/plans/<plan-name>/` (relative to the
   user's project root). Create if missing (Round 1). If it exists, read
   `meta.json` for the next round number.
3. **History scan:** run
   `python "${CLAUDE_SKILL_DIR}/scripts/analyze_history.py" --plans-dir .claude/expert-panel/plans`.
   Fall back to defaults in `references/meta-analysis.md` if it fails or is empty.
4. **Ask depth.** Print the history brief and workspace path, then
   `AskUserQuestion` (reorder so the analyzer's recommendation is first and
   marked `(Recommended)`):

   - Question: `"How deep should this review go?"` · Header: `"Review depth"`
   - `"1 round"` — *Architecture-level pass.*
   - `"2 rounds"` — *Architecture + implementation detail.*
   - `"3 rounds"` — *Adds an edge-case pass.*
   - `"Auto"` — *Iterate until GO or value drops to LOW.*

   Map label → `depth_target` (`"1"|"2"|"3"|"auto"`) and save to `meta.json`.
   Fallback without `AskUserQuestion`: print the options and read the reply.

## Step 1 — Read and gather context

Read the plan. Note the focus area if given (experts still review the whole
document). Gather surrounding context — plans miss the most damaging issues
when the panel sees only the plan text:

1. Scan for referenced files, status markers (`COMPLETE`/`FAILED`).
2. Read results files, prior versions, execution logs, configs, git log of
   recent edits to the document.
3. Build a **context brief** (1-2 paragraphs): actual results vs. plan claims,
   execution deviations, validation pass/fail, contradictions.

Save to `round-<N>/context-brief.md`. Save a verbatim copy of the plan to
`round-<N>/plan-snapshot.md` — Round 2+ diffs against it.

## Step 2 — Select the panel

Read `references/expert-selection.md`. Pick 3-4 domain experts + 1 DA (max 5).
Each expert is **specific** (titled background), **complementary** (minimal
overlap), **adversarial**.

Models: domain = `"sonnet"`; DA = `"opus"`.

Present as a table, then `AskUserQuestion` to confirm:

```
## Proposed Expert Panel — Round <N>

| # | Expert | Domain | Model | Why this perspective matters |
|---|--------|--------|-------|------------------------------|
| 1 | <title + background> | <domain> | sonnet | <what they'll catch> |
| 2 | ... | ... | sonnet | ... |
| 3 | ... | ... | sonnet | ... |
| 4 | Devil's Advocate | Cross-cutting | opus | Contradictions, gaps, assumptions |
```

- Question: `"Dispatch this panel?"` · Header: `"Dispatch panel"`
- `"Dispatch as proposed (Recommended)"` — *Send domain experts in parallel.*
- `"Cancel — I'll request changes"` — *Stop so I can describe edits.*

Fallback: append `"OK to dispatch? (yes / changes)"` to the panel message.

## Step 3 — Dispatch in two phases

### Phase 1: domain experts, parallel

Spawn ALL domain experts in ONE message (parallel Agent calls). Do NOT spawn
the DA yet. Each domain expert is isolated — must not see another's output.
Use the domain-expert template (Round 1 or Round 2+) from
`references/file-layout.md`. Model: `"sonnet"` — no exceptions. If a domain
seems to "need" Opus, split it into a more focused persona.

Save each report to `round-<N>/experts/expert-<idx>-<slug>.md`. Slug: 2-3 word
kebab-case of the specialty (`distributed-systems`, `quant-research`).

### Phase 2: devil's advocate, after

Once all domain reports are saved, spawn the DA as a single subagent using the
DA template from `references/file-layout.md`. The template differs from the
domain one — it includes every domain report as input. DA's job is
cross-cutting: gaps between experts, inconsistencies, shared assumptions, plan
contradictions. Model: `"opus"`.

Save to `round-<N>/experts/devils-advocate.md`.

**Fallback (nested-subagent contexts without Agent tool):** write each review
yourself — first all domain experts with hard persona resets between them,
then the DA with the domain reports in front of you. In the inline synthesis,
add a one-line note that experts ran sequentially instead of in parallel
(fallback mode), so the reader knows the panel-independence guarantee was
relaxed.

## Step 4 — Synthesize

Drop all personas.

1. Read all reports.
2. **Dedupe** — merge findings flagged by multiple experts; note agreement.
3. **Resolve conflicts** — present both positions and explain the tension;
   don't silently pick a side.
4. **Categorize:**
   - **Critical Blockers** — must fix before executing; otherwise misleading
     results or failure.
   - **Important** — should fix; won't invalidate results if deferred.
   - **Minor** — low impact.
5. **Don't manufacture severity.** If no critical blockers, write *"No
   critical blockers surfaced this round. The plan can execute as written."*
   Empty Critical Blockers is a valid result. Inflated severity degrades the
   skill's credibility.
6. **Concrete fixes** for each critical blocker — "change X to Y because Z",
   not "improve X".
7. **Verdict:** GO / CONDITIONAL-GO / NO-GO.

## Step 5 — Present

Use the synthesis format in `references/file-layout.md`. **Present the
synthesis inline in the conversation. Do NOT save it to disk** — the
per-expert reports already persist the substrate; the synthesis is a
presentation layer, not an artifact, and re-saving it duplicates content.
Update `meta.json` with this round's entry (panel, finding counts, verdict,
focus area).

## Step 6 — Next round?

- Verdict **GO** → stop.
- `depth_target` reached and not `auto` → stop; summarize unresolved findings.
- Otherwise → print the recommendation block, then `AskUserQuestion`:

  ```
  ## Recommendation for Round <N+1>
  Likely focus: <2-3 areas>
  Expected value: HIGH | MEDIUM | LOW
  Rationale: <one sentence>
  History signal: <what the analyzer says for this plan type>
  ```

  - Question: `"Run Round <N+1>?"` · Header: `"Next round"`
  - Order so the option matching the recommendation is first `(Recommended)`:
    - `"Yes, run Round <N+1>"` — *Same focus as the recommendation.*
    - `"No, stop here"` — *Accept current verdict and unresolved findings.*
    - `"Change the focus area"` — *Run with a different focus.*

  **If expected value is LOW, recommend stopping** even when `depth_target`
  allows more. User can override.

  Fallback: append `Run Round <N+1>? (yes / no / change focus)` to the block.

If the user gives written feedback on the round, save to
`round-<N>/feedback.md`. The analyzer reads these to tune future depth recs.

## Multi-round protocol (Round 2+)

Full protocol in `references/multi-round.md`. Summary: experts see the full
plan as context but critique ONLY the deltas and unresolved gaps. Before
Phase 1 of Round 2+:

1. **Delta map** — diff current plan vs. `round-<N-1>/plan-snapshot.md`; list
   added/modified/removed/unchanged sections. Save to `round-<N>/delta.md`.
   If the plan file was renamed/moved, ask the user for the prior version.
2. **Prior Fixes Brief** — for each Round N-1 finding: ✅ fixed (cite new
   section), ⚠️ deferred (reason), ❌ not addressed (reason). Save to
   `round-<N>/prior-fixes-brief.md`.
3. **Adapt the panel** — tilt toward whatever mechanism the Round 1 fixes
   introduced; don't reuse the same personas across rounds.
