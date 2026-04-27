# Multi-Round Protocol

Round 2+: fresh experts, delta-only critique, evolving panel, honest
stop-recommendations.

## Why fresh experts each round

LLM agents anchor on their own prior assessments. Re-asking the same expert to
review a revised plan risks anchoring to their Round 1 findings rather than
seeing the plan fresh. **You** (the synthesizer) are the memory across rounds,
not the experts. Fresh experts, plus the Prior Fixes Brief so they don't
re-flag resolved items.

## Why delta-only critique in Round 2+

Re-reviewing the whole plan wastes effort on stable material and produces
"noise findings" — things an expert in this panel would have flagged in Round 1
that the Round 1 panel chose not to. Surfacing them in Round 2 re-litigates
settled questions.

Pattern: experts see the **full plan as context** (a delta to §3.4 often
depends on §1.2), but critique **only the deltas and any unresolved gap** from
the Prior Fixes Brief.

## Delta map

Diff current plan vs. `round-<N-1>/plan-snapshot.md`. Categorize sections as
Added / Modified / Removed / Unchanged (list Unchanged explicitly so experts
know what NOT to touch).

If the diff would be misleading (heavy reformatting), ask the user for a
change summary. If the plan file was renamed/moved, ask the user for the prior
version — don't silently use the saved snapshot.

## Prior Fixes Brief

For each Round N-1 finding:
- ✅ **Fixed** — state what specifically changed; reference the new section.
  (The expert verifies sufficiency.)
- ⚠️ **Deferred** — reason and when revisited. Don't re-flag.
- ❌ **Not addressed** — reason. Expert SHOULD re-flag.

If status is unclear, ask the user. Wrong ✅ markings hide real problems.

## Adapting the panel

Round 1: architecture. Round 2+: implementation detail and new mechanisms
introduced by prior fixes. Round 3: edge cases in those mechanisms.

Examples:
| Round | Situation | Tilt |
|---|---|---|
| 1 | Original software architecture | Distributed systems + security + DX |
| 2 | Round 1 fixes added retry + backoff | Drop DX; add reliability/SRE with retry-storm experience |
| 3 | Round 2 fixes added dead-letter queue | Add data engineer who's run DLQ pipelines |

Carry the *domain* forward when it still matters — different specialist, same
lane. Don't carry the same persona (anchoring).

## When to stop

Stop if ANY:
1. Verdict is **GO**.
2. `depth_target` reached and not `auto`. Summarize unresolved findings.
3. **Last round was LOW value** — you estimated LOW, user proceeded, and
   Round N+1 surfaced nothing critical. Recommend stopping even if cap allows more.
4. **Trajectory stuck** — CONDITIONAL-GO → CONDITIONAL-GO → CONDITIONAL-GO.
   Panel format isn't helping. Recommend a different intervention (plan
   rework, single human expert on the stuck area), not another round.

## Recommendation block

Produce this after every round that isn't GO. Be honest — credibility comes
from recommending stopping when a round won't help.

```
## Recommendation for Round <N+1>
Likely focus: <2-3 specific areas — name the mechanisms, sections, or risks>
Expected value: HIGH | MEDIUM | LOW
Rationale: <one or two sentences>
History signal: <what the analyzer says about plans of this type>
```

### Calibrating value

- **HIGH** — last round surfaced 2+ criticals AND fixes introduce new untested
  mechanisms; or substantial new unreviewed content; or history supports it.
- **MEDIUM** — 1 critical (now fixed) + several importants; small additions
  not new mechanisms; mixed history signal.
- **LOW** — only minor/important findings last round; few new sections;
  history shows plans of this type rarely benefit at this point; trajectory
  stuck.

When LOW, **recommend stopping** in your message. User can override.

## Feedback capture

If the user writes feedback after a round ("felt redundant", "security expert
was the only useful one", "wanted a UX angle"), save to
`round-<N>/feedback.md`. The analyzer reads these — patterns across plans
tighten future depth recommendations.
