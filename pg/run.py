"""Proving Ground pipeline: mine -> ideate -> select -> generate+repair -> Harbor matrix.

Usage:
  python pg/run.py --llm mock               # deterministic mock model, no keys, offline
  python pg/run.py --llm live               # real models (needs GEMINI_API_KEY in .env)
  PG_REPLAY=1 python pg/run.py --llm live   # replay a recorded live run from cache/
"""

import argparse
import json
import os
import time
from pathlib import Path

from env import ROOT, WORK
from generate import build_task
from llm import backend
from harbor_check import check
from ideate import propose, select

REPO = ROOT / "workspace" / "click"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=5)
    ap.add_argument("--ideas", type=int, default=12)
    ap.add_argument("--out", type=Path, default=ROOT / "tasks")
    ap.add_argument("--skip-harbor", action="store_true")
    ap.add_argument("--llm", choices=["mock", "live"], help="default: live if a key is set")
    args = ap.parse_args()
    if args.llm:
        os.environ["PG_LLM"] = args.llm
    WORK.mkdir(exist_ok=True)
    print(f"LLM backend: {backend()}")

    print(f"[1/4] ideating candidate features (asking for {args.ideas})")
    ideas, model = propose(REPO, n=args.ideas)
    chosen, rejected = select(REPO, ideas, count=len(ideas))  # ranked, diverse first
    print(f"      {len(ideas)} ideas from {model}; {len(rejected)} rejected (novelty critic + name leak check)")

    built, results = [], []
    print(f"[2/4] generating tasks until {args.count} validate")
    tried = []
    # Pass 1: one task per behaviour axis. Pass 2: fill up with any remaining idea.
    for one_per_axis in (True, False):
        for idea in chosen:
            if len(built) == args.count:
                break
            if idea in tried or (one_per_axis and idea["axis"] in {b["axis"] for b in built}):
                continue
            tried.append(idea)
            print(f"  -> {idea['slug']} [{idea['axis']}]")
            t = time.time()
            r = build_task(REPO, idea, args.out)
            r["seconds"] = round(time.time() - t)
            results.append(r)
            if r["ok"]:
                built.append(idea)

    harbor = []
    if not args.skip_harbor:
        print("[3/4] Harbor validation matrix (lint, nop=0.0, oracle=1.0)")
        for idea in built:
            h = check(args.out / idea["slug"])
            harbor.append(h)
            print(f"  {idea['slug']}: lint={h['lint_ok']} nop={h['nop']['reward']} "
                  f"oracle={h['oracle']['reward']} {'PASS' if h['ok'] else 'FAIL'}")

    summary = {
        "llm_backend": backend(), "ideas": ideas, "rejected": rejected, "builds": results, "harbor": harbor,
        "tasks": [i["slug"] for i in built],
    }
    (ROOT / "evidence").mkdir(exist_ok=True)
    (ROOT / "evidence" / "run_summary.json").write_text(json.dumps(summary, indent=2))
    ok = sum(h["ok"] for h in harbor) if harbor else len(built)
    print(f"[4/4] {len(built)} tasks built, {ok} pass the Harbor matrix -> evidence/run_summary.json")


if __name__ == "__main__":
    main()
