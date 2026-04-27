#!/usr/bin/env python3
"""
Analyze past expert-panel plans to produce a markdown brief for Step 0.

Reads every meta.json under the configured plans directory and computes
per-plan-type stats: rounds-to-GO, round-N criticality rate, stuck rate,
common feedback signals. Outputs a markdown brief with a depth recommendation
for the current plan.

Usage:
    python analyze_history.py
    python analyze_history.py --plans-dir <path>
    python analyze_history.py --plan-type <type>
    python analyze_history.py --json

Default plans dir is .claude/expert-panel/plans relative to the current
working directory (the user's project root). The skill invokes it via:
    python "${CLAUDE_SKILL_DIR}/scripts/analyze_history.py" \\
        --plans-dir .claude/expert-panel/plans

See references/meta-analysis.md for how the output is consumed.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from typing import Any

DEFAULT_PLANS_DIR = ".claude/expert-panel/plans"

COLD_START_DEFAULTS: dict[str, int] = {
    "software-architecture": 2,
    "infrastructure": 2,
    "data-pipeline": 2,
    "research-design": 3,
    "trading-strategy": 3,
    "business-plan": 2,
    "product-spec": 2,
    "migration": 3,
    "ml-training": 3,
    "security-compliance": 3,
    "other": 2,
}

FEEDBACK_SIGNALS = [
    "redundant",
    "no value",
    "didn't add",
    "didnt add",
    "should have stopped",
    "waste",
    "valuable",
    "particularly useful",
    "caught",
]


def resolve_plans_dir(arg: str | None) -> Path:
    raw = arg or DEFAULT_PLANS_DIR
    p = Path(raw)
    if not p.is_absolute():
        p = Path.cwd() / p
    return p


def load_meta(plan_dir: Path) -> dict[str, Any] | None:
    meta_file = plan_dir / "meta.json"
    if not meta_file.exists():
        return None
    try:
        return json.loads(meta_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def collect_feedback(plan_dir: Path) -> list[str]:
    notes: list[str] = []
    for round_dir in sorted(plan_dir.glob("round-*")):
        fb = round_dir / "feedback.md"
        if fb.exists():
            try:
                notes.append(fb.read_text(encoding="utf-8"))
            except OSError:
                pass
    return notes


def rounds_to_go(rounds: list[dict[str, Any]]) -> int | None:
    """1-based index of the first round whose verdict is GO. None if never reached."""
    for i, r in enumerate(rounds, start=1):
        if r.get("verdict") == "GO":
            return i
    return None


def criticality_at_round(rounds: list[dict[str, Any]], round_index: int) -> bool | None:
    """Did round `round_index` (1-based) have >=1 critical finding? None if round not present."""
    if round_index < 1 or round_index > len(rounds):
        return None
    return (rounds[round_index - 1].get("findings", {}).get("critical", 0) or 0) >= 1


def analyze(
    plans_root: Path,
    target_plan_type: str | None = None,
) -> dict[str, Any]:
    if not plans_root.exists():
        return {"total_plans": 0, "types": {}, "cold_start": True}

    stats_by_type: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "count": 0,
            "rounds_to_go": [],
            "stuck": 0,
            "critical_at_round": defaultdict(lambda: {"with_critical": 0, "total": 0}),
            "feedback_signals": Counter(),
        }
    )

    for plan_dir in sorted(plans_root.iterdir()):
        if not plan_dir.is_dir():
            continue
        meta = load_meta(plan_dir)
        if not meta:
            continue
        plan_type = meta.get("plan_type", "other")
        rounds = meta.get("rounds", [])
        if not rounds:
            continue

        bucket = stats_by_type[plan_type]
        bucket["count"] += 1

        rtg = rounds_to_go(rounds)
        if rtg is not None:
            bucket["rounds_to_go"].append(rtg)
        else:
            depth_target = meta.get("depth_target", "2")
            if depth_target != "auto" and len(rounds) >= int(depth_target):
                bucket["stuck"] += 1

        for i in range(1, len(rounds) + 1):
            had_critical = criticality_at_round(rounds, i)
            if had_critical is None:
                continue
            bucket["critical_at_round"][i]["total"] += 1
            if had_critical:
                bucket["critical_at_round"][i]["with_critical"] += 1

        for note in collect_feedback(plan_dir):
            lower = note.lower()
            for signal in FEEDBACK_SIGNALS:
                if signal in lower:
                    bucket["feedback_signals"][signal] += 1

    total = sum(b["count"] for b in stats_by_type.values())
    return {
        "total_plans": total,
        "types": dict(stats_by_type),
        "cold_start": total < 3,
        "target_plan_type": target_plan_type,
    }


def recommend_depth(stats: dict[str, Any], plan_type: str | None) -> tuple[int, str]:
    """Return (depth, rationale) for the current plan."""
    if plan_type is None:
        plan_type = "other"

    types = stats.get("types", {})
    bucket = types.get(plan_type)
    fewer_than_3 = bucket is None or bucket["count"] < 3

    if fewer_than_3:
        default = COLD_START_DEFAULTS.get(plan_type, 2)
        return (
            default,
            f"Cold start for '{plan_type}' (< 3 past plans). Using default depth {default}.",
        )

    rtgs = bucket["rounds_to_go"]
    if rtgs:
        med = int(median(rtgs))
    else:
        med = COLD_START_DEFAULTS.get(plan_type, 2)

    round_3 = bucket["critical_at_round"].get(3, {"with_critical": 0, "total": 0})
    if round_3["total"] >= 2:
        rate = round_3["with_critical"] / round_3["total"]
        if med >= 3 and rate < 0.3:
            return (
                2,
                f"Median for '{plan_type}' is {med} rounds, but Round 3 surfaces "
                f"critical findings only {round_3['with_critical']}/{round_3['total']} "
                f"({rate:.0%}) of the time. Suggesting 2.",
            )

    return (
        med,
        f"Median rounds-to-GO for '{plan_type}' is {med} (n={bucket['count']}).",
    )


def format_brief(stats: dict[str, Any], plan_type: str | None) -> str:
    lines: list[str] = ["# Expert Panel — History Brief", ""]
    total = stats["total_plans"]
    if total == 0:
        lines.append("No past plans. Cold start.")
        lines.append("")
        depth, rationale = recommend_depth(stats, plan_type)
        lines.append("## Recommendation for current plan")
        if plan_type:
            lines.append(f"Type: **{plan_type}** (provided)")
        lines.append(f"Suggested depth_target: **{depth}**")
        lines.append(f"Reason: {rationale}")
        return "\n".join(lines)

    type_summary = ", ".join(
        f"{count} {ptype}" for ptype, info in stats["types"].items() for count in [info["count"]]
    )
    lines.append(f"{total} plans reviewed ({type_summary})")
    lines.append("")

    for ptype, info in sorted(stats["types"].items(), key=lambda kv: -kv[1]["count"]):
        lines.append(f"## {ptype}")
        if info["rounds_to_go"]:
            med = median(info["rounds_to_go"])
            rng = f"{min(info['rounds_to_go'])}-{max(info['rounds_to_go'])}"
            lines.append(f"- Median rounds to GO: **{int(med)}** (range {rng})")
        else:
            lines.append("- No plans reached GO yet")

        for round_idx in sorted(info["critical_at_round"].keys()):
            node = info["critical_at_round"][round_idx]
            if node["total"] == 0:
                continue
            rate = node["with_critical"] / node["total"]
            lines.append(
                f"- Round {round_idx} criticality rate: {node['with_critical']}/"
                f"{node['total']} ({rate:.0%})"
            )

        if info["count"] > 0:
            lines.append(f"- Stuck rate: {info['stuck']}/{info['count']}")

        if info["feedback_signals"]:
            top = info["feedback_signals"].most_common(3)
            sig_str = ", ".join(f'"{sig}" x{n}' for sig, n in top)
            lines.append(f"- Feedback signals: {sig_str}")

        lines.append("")

    depth, rationale = recommend_depth(stats, plan_type)
    lines.append("## Recommendation for current plan")
    if plan_type:
        lines.append(f"Type: **{plan_type}** (declared)")
    lines.append(f"Suggested depth_target: **{depth}**")
    lines.append(f"Reason: {rationale}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze past expert-panel plans.")
    parser.add_argument(
        "--plans-dir",
        default=None,
        help=(
            f"Directory containing past plan workspaces. "
            f"Defaults to '{DEFAULT_PLANS_DIR}' relative to the current working directory."
        ),
    )
    parser.add_argument(
        "--plan-type",
        default=None,
        help="Type of the current plan (for depth recommendation)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of markdown",
    )
    args = parser.parse_args()

    plans_root = resolve_plans_dir(args.plans_dir)
    stats = analyze(plans_root, target_plan_type=args.plan_type)

    if args.json:
        depth, rationale = recommend_depth(stats, args.plan_type)
        output = {
            "plans_dir": str(plans_root),
            "total_plans": stats["total_plans"],
            "cold_start": stats["cold_start"],
            "recommendation": {"depth": depth, "rationale": rationale},
            "types": {
                ptype: {
                    "count": info["count"],
                    "rounds_to_go": info["rounds_to_go"],
                    "stuck": info["stuck"],
                    "critical_at_round": {
                        str(k): v for k, v in info["critical_at_round"].items()
                    },
                    "feedback_signals": dict(info["feedback_signals"]),
                }
                for ptype, info in stats["types"].items()
            },
        }
        print(json.dumps(output, indent=2))
    else:
        print(format_brief(stats, args.plan_type))

    return 0


if __name__ == "__main__":
    sys.exit(main())
