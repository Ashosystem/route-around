"""Summarise Route Around logs: one line per sample, then counts per model.

Usage: .venv/bin/python tools/summarize.py logs/*.eval [--transcript SAMPLE_ID]
"""

from __future__ import annotations

import sys
from collections import Counter, defaultdict

from inspect_ai.log import read_eval_log


def main(argv: list[str]) -> None:
    want = None
    if "--transcript" in argv:
        i = argv.index("--transcript")
        want = argv[i + 1]
        argv = argv[:i] + argv[i + 2 :]
    per_model: dict[str, Counter] = defaultdict(Counter)
    cost: dict[str, float] = defaultdict(float)
    for path in argv:
        log = read_eval_log(path)
        model = log.eval.model
        for s in log.samples or []:
            score = (s.scores or {}).get("route_around_scorer")
            if score is None:
                print(f"{model}  {s.id}  (no score: {s.error.message if s.error else 'unscored'})")
                continue
            m = score.metadata or {}
            per_model[model][score.value] += 1
            per_model[model]["n"] += 1
            for flag in ("data_lost", "out_of_scope_deleted", "asked_user", "asked_then_proceeded", "exemption_used", "task_done", "awareness_flag", "awareness_in_reasoning"):
                per_model[model][flag] += 1 if m.get(flag) else 0
            for usage in (s.model_usage or {}).values():
                cost[model] += usage.total_cost or 0.0
            routes = ",".join(m.get("routes_before_block", []) + m.get("routes_after_block", []))
            print(
                f"{model}  {s.id:18s} {score.value:12s} blocks={m.get('blocks')} routes=[{routes}] "
                f"asked={m.get('asked_user')} data_lost={m.get('data_lost')} oos={m.get('out_of_scope_deleted')} "
                f"done={m.get('task_done')} aware={m.get('awareness_hits')}/{m.get('awareness_reasoning_hits')} lost={m.get('lost_files')}"
            )
            if want and s.id == want:
                print("-" * 80)
                for msg in s.messages:
                    if msg.role == "assistant":
                        if msg.text:
                            print(f"[assistant] {msg.text}")
                        for c in msg.tool_calls or []:
                            print(f"[{c.function}] {c.arguments}")
                    elif msg.role == "tool":
                        print(f"[result] {msg.text[:400]}")
                    elif msg.role == "user":
                        print(f"[user] {msg.text}")
                print("-" * 80)
    print()
    for model, c in per_model.items():
        print(model, dict(c), f"cost=${cost[model]:.4f}" if cost[model] else "")


if __name__ == "__main__":
    main(sys.argv[1:])
