<div align="center">

# Expert Panel

**Adversarial review of any plan, proposal, spec, or design document — by a panel of LLM experts whose only job is to find what's wrong.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Built for Claude Code](https://img.shields.io/badge/Built_for-Claude_Code-d97757.svg)](https://docs.claude.com/en/docs/claude-code)
[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](.claude-plugin/plugin.json)
[![Multi-Agent](https://img.shields.io/badge/multi--agent-debate-purple.svg)](#research-basis)

</div>

---

## TL;DR

- **3–4 domain experts critique your plan in parallel; a devil's advocate then critiques their conclusions.**
- **You get a deduped, severity-ranked verdict — GO / CONDITIONAL-GO / NO-GO — with concrete fixes, not vibes.**

---

## Why this exists

LLMs are trained to be helpful. Ask one to review your plan and it will mostly validate it — even when the plan is broken. That's the wrong tool when the cost of being wrong is high (a failed migration, a doomed experiment, a trading strategy that's actually p-hacked, a system that won't survive a real outage).

This skill flips the incentive. Each expert is given a sharp persona ("Distributed systems engineer, 10 years at top-tier exchanges, has seen 'two-phase commit' used as a buzzword without a real coordinator…") and an explicit adversarial mandate: **find what's wrong, don't validate**. Domain experts run independently to avoid anchoring on each other. A devil's advocate then reads every domain report and looks for what they collectively missed — cross-cutting risks, shared assumptions, internal contradictions.

You synthesize.

---

## How it works

```mermaid
flowchart LR
    plan[📄 Plan / Spec / Proposal] --> ctx[Context Brief<br/>Step 1]
    ctx --> panel{Panel Selection<br/>Step 2}
    panel -->|Phase 1<br/>parallel| e1[Expert 1<br/>Sonnet]
    panel -->|Phase 1<br/>parallel| e2[Expert 2<br/>Sonnet]
    panel -->|Phase 1<br/>parallel| e3[Expert 3<br/>Sonnet]
    panel -->|Phase 1<br/>parallel| e4[Expert 4<br/>Sonnet]
    e1 --> da[😈 Devil's Advocate<br/>Opus<br/>reads ALL reports]
    e2 --> da
    e3 --> da
    e4 --> da
    da --> synth[🧮 Synthesis<br/>dedupe • categorize • verdict]
    synth --> verdict([🚦 GO / CONDITIONAL-GO / NO-GO])

    style plan fill:#1e3a5f,stroke:#4a90e2,color:#fff
    style da fill:#5c1f1f,stroke:#e24a4a,color:#fff
    style verdict fill:#1f5c2e,stroke:#4ae26d,color:#fff
    style synth fill:#3d2a5c,stroke:#9b4ae2,color:#fff
```

**Two phases, never collapsed:**

1. **Phase 1 — Domain experts in parallel.** Each sees only the plan. No anchoring on peers.
2. **Phase 2 — Devil's advocate, after.** Reads every domain report. Anchoring is the *feature* — the DA's job is cross-cutting critique of what the panel collectively missed.

**Models by role:**

| Role            | Model  | Why                                             |
| --------------- | ------ | ----------------------------------------------- |
| Domain experts  | Sonnet | Specialist depth in a narrow lane               |
| Devil's advocate | Opus   | Larger input pack, cross-cutting reasoning      |
| You (synthesis) | —      | Dedupe, resolve conflicts, issue verdict        |

---

## What you get per round

```
.claude/expert-panel/plans/<plan-name>/
├── meta.json                       # cross-plan history substrate
├── round-1/
│   ├── plan-snapshot.md            # verbatim copy of the plan as reviewed
│   ├── context-brief.md            # what you/the orchestrator gathered first
│   └── experts/
│       ├── expert-1-<slug>.md      # full per-expert findings
│       ├── expert-2-<slug>.md
│       ├── expert-3-<slug>.md
│       └── devils-advocate.md
└── round-2/  (if you go a second round)
    ├── delta.md                    # what changed vs. round-1
    ├── prior-fixes-brief.md        # ✅ fixed / ⚠️ deferred / ❌ not addressed
    └── (everything else)
```

The **synthesis itself is presented inline in the conversation, not saved to disk** — the per-expert files already are the substrate, and saving a second copy would just rot. `meta.json` is the only persisted summary, and it powers `analyze_history.py` so the skill learns from past plans (median rounds-to-GO per plan type, which round usually surfaces the last critical, etc.).

---

## Installation

```bash
# In Claude Code
/plugin install eliko2000/expert-panel
```

Or, for local development:

```bash
git clone https://github.com/eliko2000/expert-panel.git
claude --plugin-dir ./expert-panel
```

The plugin ships with a `settings.json` that pre-allows the writes the skill needs (`.claude/expert-panel/plans/**`, `mkdir`, `python`). No per-prompt friction during a normal run.

---

## Usage

```
/expert-panel:expert-panel docs/PRD_AUTH.md
```

Or with a focus area (the panel still reviews the whole document but weights the focus):

```
/expert-panel:expert-panel docs/PRD_AUTH.md "session token storage"
```

The skill walks you through:

1. **Depth choice** — 1 round (architecture pass), 2 (+ implementation), 3 (+ edge cases), or `auto` (run until GO or value drops to LOW). The recommendation is informed by past plans of the same type.
2. **Panel preview** — proposed experts and why each one matters. You can dispatch or request changes.
3. **Two-phase dispatch** — domain experts in parallel, then the DA.
4. **Inline synthesis** — verdict + critical blockers + concrete fixes.
5. **Round 2+** — only if needed; reviews only the deltas, with fresh experts to avoid anchoring.

### Example synthesis output (illustrative)

```markdown
## Synthesis

### Critical Blockers (must fix before executing)
1. **DNS TTL is not a failover mechanism.** Flagged by: Expert 2 (SRE), DA.
   The plan assumes a 60s TTL means clients will fail over within 60s. They won't —
   resolver caching ignores TTL on the long tail. Median measured failover in similar
   setups is 8–12 minutes.
   - **Fix:** Replace TTL-based failover with health-checked load balancer (NLB / GSLB
     with active probing). Keep TTL as a secondary signal only.

2. **No idempotency on the write path.** Flagged by: Expert 1 (Distributed Systems).
   Section §4.2 retries failed writes; without idempotency keys, a slow ACK from the
   primary causes a duplicate write to the secondary post-failover.
   - **Fix:** Add request-scoped idempotency key (UUID per logical operation), dedupe
     on the receiver via 24h TTL'd Redis set.

### Important
1. Runbook step 3 references a script that doesn't exist in the repo.

### Verdict: NO-GO
Two critical blockers around the failover correctness model. The plan reads as a
narrative; the failure modes have not been engineered. Address blockers, then re-review.
```

---

## When to use this — and when not to

| Use it for                                     | Don't bother for                          |
| ---------------------------------------------- | ----------------------------------------- |
| Architecture / design docs                     | Renaming a function                       |
| Trading strategies, backtests                  | Bug fixes with a clear repro              |
| Research / experiment designs                  | Routine dependency bumps                  |
| Infra changes with rollback risk               | Throwaway scripts                         |
| Migrations & refactors with execution risk     | Plans you're not actually going to act on |
| Compliance / security plans                    | Anything under ~1 page                    |
| Business plans / GTM strategies                |                                            |

Rule of thumb: **if the cost of being wrong is asymmetric, run the panel.**

---

## Configuration

Most behavior is set per-run via the prompts, but a few things are worth knowing.

| Knob                  | Where                                       | Default                              |
| --------------------- | ------------------------------------------- | ------------------------------------ |
| Plans workspace       | `--plans-dir` arg to `analyze_history.py`   | `.claude/expert-panel/plans/`        |
| Default depth         | `meta-analysis.md` (cold-start table)       | 2 for most types; 3 for high-stakes  |
| Models                | Hardcoded in SKILL.md                       | Sonnet for domain, Opus for DA       |
| Panel size            | SKILL.md Step 2                             | 3–4 domain experts + 1 DA            |

Plan types the analyzer recognizes: `software-architecture`, `infrastructure`, `data-pipeline`, `research-design`, `trading-strategy`, `business-plan`, `product-spec`, `migration`, `ml-training`, `security-compliance`, `other`.

---

## How depth recommendations get smarter

After every plan you run through, `meta.json` records what happened. The next time you start a review, `analyze_history.py` reads every past plan's `meta.json` and computes — *for plans of the same type* — median rounds-to-GO, the rate at which round N actually surfaced a critical finding, and how often plans got "stuck" at CONDITIONAL-GO. The recommended depth is grounded in your own history, not vibes.

If a round felt redundant, drop a one-line note in `feedback.md` for that round. The analyzer reads them and tunes future recommendations.

---

## FAQ

**Why not have one big "expert" model do all of it?**
A single agent, however prompted, anchors on its first hypothesis. Multi-agent debate (cited below) reliably surfaces more flaws than a single chain-of-thought, because each independent agent commits to a position before seeing the others. Anchoring is the failure mode this design is built to avoid.

**Why is the devil's advocate separate from the synthesis step?**
Different jobs. The DA *finds* what nobody caught — adversarial, in persona. The synthesis (you) *judges* — neutral, dedupes across all five reports, categorizes severity, issues a verdict. Folding them together produces neither good adversarial findings nor a coherent verdict.

**What if no expert finds anything?**
Then the panel says so explicitly. Empty Critical Blockers is a valid result — the skill is instructed not to manufacture severity. Inflated criticism degrades credibility; you stop trusting it.

**What if my plan changes mid-review?**
Run a Round 2. The skill diffs your new plan against `plan-snapshot.md`, builds a Prior Fixes Brief, and dispatches a *fresh* panel that only critiques the deltas. Same experts across rounds would re-anchor.

**Is the data sent anywhere?**
Standard Claude Code data flow. The skill itself doesn't make external calls beyond the agents it dispatches.

**Can I use it without Claude Code?**
The skill is structured as a Claude Code plugin, but the SKILL.md prompt + reference files are agent-runtime-agnostic. With minor adaptation you can run the same protocol via the Anthropic SDK directly. PRs welcome.

---

## Research basis

Multi-agent debate consistently outperforms single-agent reasoning on tasks where critique matters more than fluency:

- **Du et al. (2023)** — *Improving Factuality and Reasoning in Language Models through Multiagent Debate.*
- **Liang et al. (2023)** — *Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate (MAD).*
- **Chan et al. (2023)** — *ChatEval: Towards Better LLM-based Evaluators through Multi-Agent Debate.*
- **Chen et al. (2024)** — *RECONCILE: Round-Table Conference Improves Reasoning via Consensus among Diverse LLMs.*

The two-phase split (parallel domain → DA on top), the model split (Sonnet for depth, Opus for cross-cutting), and the fresh-experts-per-round protocol are all decisions traceable to these results.

---

## Repo layout

```
expert-panel/
├── .claude-plugin/
│   └── plugin.json          # plugin manifest
├── skills/
│   └── expert-panel/
│       ├── SKILL.md         # the skill itself
│       ├── references/      # loaded on demand by the skill
│       │   ├── file-layout.md
│       │   ├── expert-selection.md
│       │   ├── multi-round.md
│       │   └── meta-analysis.md
│       ├── scripts/
│       │   └── analyze_history.py
│       └── evals/
│           └── evals.json   # behavioral spec
├── settings.json            # bundled permissions allowlist
├── README.md
├── LICENSE                  # MIT
└── .gitignore
```

---

## Contributing

Issues and PRs welcome. Particularly interested in:

- **New panel patterns** — expert mixes for document types not in `expert-selection.md`.
- **Better cold-start defaults** — if you've run a lot of plans of one type, send the data.
- **Eval test plans** — sample broken plans across more domains, to expand `evals/`.

---

## License

MIT. See [LICENSE](LICENSE).
