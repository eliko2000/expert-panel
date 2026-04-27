# Meta-Analysis: Using Past Plans for Depth

`scripts/analyze_history.py` reads everything in the configured plans
directory (`.claude/expert-panel/plans/` by default) and prints a brief used
in Step 0. This file explains how to read it and what to do when the script
isn't available.

## What the analyzer computes (per plan type)

- **Plans reviewed** (count).
- **Median rounds-to-GO** (ignoring plans still open).
- **Round-N criticality rate** — % of Round N reviews that surfaced 1+ critical.
  Low rate at high N = later rounds rarely add value for this type.
- **Stuck rate** — % of plans that hit `depth_target` without GO.
- **Feedback signals** — phrases from `feedback.md` like "redundant", "no value",
  "should have stopped earlier".

Plus a depth recommendation for the current plan based on its `plan_type`.

## Classifying the current plan

`plan_type` values are in `file-layout.md`. The analyzer segments by whatever
`plan_type` you set in `meta.json`. No NLP step — classification is the user's
own labeling. When unsure, ask the user rather than guess (misclassified plan
gets misleading history).

## Cold-start defaults

When fewer than 3 past plans of the type exist, use these:

| Plan type | Default depth |
|---|---|
| software-architecture, infrastructure, data-pipeline, business-plan, product-spec, other | 2 |
| research-design, trading-strategy, migration, ml-training, security-compliance | 3 |

Rationale: domains where a missed flaw is expensive (research, trading,
security, migration, ML) default to 3 rounds; more conventional domains to 2.

The default is just the recommendation — always show all options (1/2/3/auto).

## Brief format (what the analyzer prints)

```
# Expert Panel — History Brief

7 plans reviewed (4 software-architecture, 2 research-design, 1 trading-strategy)

## software-architecture
- Median rounds to GO: 2 (range 1-3)
- Round 3 criticality rate: 1/4 (25%)
- Stuck rate: 0/4
- Feedback signals: "Round 3 redundant" mentioned 1x

## Recommendation for current plan
Type: software-architecture
Suggested depth_target: 2
Reason: Round 3 surfaces critical findings only 25% of the time for this type.
```

## Improving the analyzer over time

Two things make it better as plans accumulate:
1. **Accurate `plan_type` in meta.json** — without it, no segmentation.
2. **Honest feedback.md** — "Round 3 added no value, should have stopped at 2"
   trains future depth recs.

After a plan ends (GO or user closes), ask once for optional feedback:
*"Any note on this review? A round that felt redundant or particularly valuable?"*
Don't push.

## Inline fallback (no Python)

1. List subdirs of the plans directory — each is a past plan.
2. Read `meta.json`. Skip if missing/malformed.
3. Group by `plan_type`. Per group compute: count, rounds-to-GO (1-based index
   of first `verdict: "GO"`), stuck (no GO + reached depth_target),
   per-round `findings.critical > 0` rate.
4. Use the cold-start defaults for any type with <3 plans.
5. Present the brief.
