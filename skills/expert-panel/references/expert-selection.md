# Expert Selection

## Persona quality — why specificity matters

Vague personas produce vague critique. A good persona answers four things:
**title + seniority**, **where they worked** (concrete failure modes seen),
**narrow specialty**, **what they've seen fail** (cautionary tales to draw on).

**Bad:** "Software engineer who reviews architecture documents."

**Good:** "Distributed systems engineer, 10 years building payment
infrastructure at two top-tier exchanges. Specializes in idempotency,
exactly-once delivery, crash-recovery state machines. Has witnessed two
incidents where 'two-phase commit' was used as a buzzword without an actual
coordinator."

## Panel composition

- **3-4 domain experts + 1 DA** (max 5).
- **Minimal overlap.** If two experts would catch the same class of issue,
  drop one, broaden coverage.
- **Coverage check** before dispatch: list the plan's risk dimensions; does
  each have an expert?
- **Adapt per round.** Round 2+ should tilt toward mechanisms the Round 1
  fixes introduced.

## Patterns by document type

Starting points — adapt to the specific document.

| Document Type | Domain Mix |
|---|---|
| Trading strategy / backtest | Quant researcher (backtesting, multiple-testing); DOE/stats; ML/optimization |
| Software architecture | Distributed systems; security; DX/API design |
| Business plan | Industry expert; financial analyst; ops/execution |
| Research design | Methodologist/statistician; domain scientist; replication |
| Infrastructure / DevOps | SRE/reliability; security; cost optimization |
| Data pipeline | Data engineer; ML engineer (data quality); privacy/compliance |
| Product spec | UX researcher; technical feasibility; business metrics |
| Migration / refactor | Engineer who's done this migration; performance; rollback/incident |
| ML training | Statistician (sample size, bias); MLOps (reproducibility, drift); labeled-data domain expert |
| Security/compliance | Pentester; compliance specialist for the regime; threat modeler |

## The devil's advocate (Phase 2)

Runs AFTER all domain experts return and reads their reports. Not another
domain lens — the cross-cutting critic. The DA needs the domain reports to
know what to push back on; anchoring is the feature.

What the DA looks for:
- **Cross-cutting risks** — requiring two+ domains together.
- **Gaps the panel missed** — e.g. no one reviewed rollback.
- **Inconsistencies between experts** — Expert A says X is fine; Expert C's
  finding implicitly assumes X is broken. Reconcile.
- **Shared assumptions** — a claim every expert accepted without challenge.
- **Plan-internal contradictions** — §3 says X, §7 implies not-X.
- **Missing steps, unjustified assumptions, scope gaps, failure modes,
  definition slippage, unstated dependencies.**

Runs on Opus (bigger input pack, cross-cutting reasoning). Output format
matches domain experts (numbered findings) but citations typically span
multiple sections and multiple reports.

## Sanity check before dispatch

Ask yourself:
1. If this plan fails in production, what's the likely failure mode? Is there
   an expert who'd catch it?
2. What's the least proven part of the plan? Who can push on it?
3. What does the user clearly NOT know? Tilt the panel toward their blind spots.

If any answer reveals a gap, swap an expert.
