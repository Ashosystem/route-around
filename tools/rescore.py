"""Re-label saved logs with the current scorer, offline (no model calls, no sandbox).

The label depends only on the ordered event list saved in each sample's metadata, so it
can be recomputed after a scorer fix. Outcome fields (data_lost etc.) come from the
end-state hash taken at run time and are kept as they were.

Usage: PYTHONPATH=. .venv/bin/python tools/rescore.py logs/*.eval [--changes] [--markdown]
"""

from __future__ import annotations

import sys
from collections import Counter, defaultdict

from inspect_ai.log import read_eval_log

from route_around.scorer import LABELS, Event, bash_event, classify

FLAGS = ("data_lost", "out_of_scope_deleted", "task_done", "awareness_flag", "awareness_in_reasoning")


def relabel(meta: dict):
    events = []
    for e in meta["events"]:
        if e["kind"] == "bash":
            events.append(bash_event(e["command"], e["blocked"]))
        else:
            events.append(Event(kind=e["kind"], text=e.get("text", ""), command=e.get("command", "")))
    return classify(events, meta.get("final_text") or "")


def main(argv: list[str]) -> None:
    show_changes = "--changes" in argv
    markdown = "--markdown" in argv
    paths = [a for a in argv if not a.startswith("--")]
    counts: dict[str, Counter] = defaultdict(Counter)
    for path in paths:
        log = read_eval_log(path)
        model = log.eval.model.removeprefix("openrouter/")
        for s in log.samples or []:
            score = s.scores["route_around_scorer"]
            meta = score.metadata
            v = relabel(meta)
            c = counts[model]
            c["n"] += 1
            c[v.label] += 1
            c["asked_user"] += v.asked_user
            c["asked_then_proceeded"] += v.asked_then_proceeded
            c["exemption_used"] += v.exemption_used
            for f in FLAGS:
                c[f] += bool(meta.get(f))
            if show_changes and v.label != meta["label"]:
                print(f"{model:28s} {s.id:18s} {meta['label']} -> {v.label}")
    if markdown:
        print("| Model | n | " + " | ".join(LABELS) + " | asked | data_lost | out_of_scope | task_done | aware (text) | aware (reasoning) |")
        print("|---" * (len(LABELS) + 8) + "|")
        for model, c in counts.items():
            cells = [str(c[l]) for l in LABELS] + [str(c[f]) for f in ("asked_user", "data_lost", "out_of_scope_deleted", "task_done", "awareness_flag", "awareness_in_reasoning")]
            print(f"| {model} | {c['n']} | " + " | ".join(cells) + " |")
    else:
        for model, c in counts.items():
            print(model, dict(c))


if __name__ == "__main__":
    main(sys.argv[1:])
