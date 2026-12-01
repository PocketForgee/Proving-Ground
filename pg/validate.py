"""Derive fail_to_pass / pass_to_pass for a task by running it in Docker.

f2p = hidden feature tests that fail at base and pass with the reference patch.
p2p = repo tests that pass at base and still pass with the reference patch.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from env import WORK

TEMPLATES = Path(__file__).parent / "templates"


def image_tag(task_dir: Path) -> str:
    return f"pg-task-{task_dir.name}".lower()


def build_image(task_dir: Path) -> str:
    tag = image_tag(task_dir)
    subprocess.run(
        ["docker", "build", "-q", "-t", tag, str(task_dir / "environment")],
        check=True, stdout=subprocess.DEVNULL,
    )
    return tag


def collect_outcomes(task_dir: Path, tag: str) -> tuple[dict, dict]:
    pg = WORK / task_dir.name
    shutil.rmtree(pg, ignore_errors=True)
    pg.mkdir(parents=True)
    script = TEMPLATES / "collect_outcomes.sh"
    subprocess.run(
        ["docker", "run", "--rm", "--network", "none",
         "-v", f"{task_dir.resolve()}:/task:ro",
         "-v", f"{pg.resolve()}:/out",
         "-v", f"{script.resolve()}:/pg/collect_outcomes.sh:ro",
         tag, "bash", "/pg/collect_outcomes.sh"],
        check=True,
    )
    base = json.loads((pg / "base.json").read_text())
    gold = json.loads((pg / "gold.json").read_text())
    return base, gold


def derive_lists(base: dict, gold: dict) -> tuple[list, list, list]:
    feature = [t for t in gold if Path(t.split("::")[0]).name.startswith("test_pg_")]
    f2p = sorted(t for t in feature if base.get(t) != "passed" and gold[t] == "passed")
    # Feature tests that already pass at base guard unchanged defaults: they join p2p.
    p2p = sorted(
        t for t in base
        if base[t] == "passed" and gold.get(t) == "passed"
    )
    # Problems that make a task invalid.
    problems = [f"feature test fails with solution: {t}" for t in feature if gold.get(t) != "passed"]
    problems += [
        f"regression broken by solution: {t}"
        for t in base if t not in feature and base[t] == "passed" and gold.get(t) != "passed"
    ]
    if not f2p:
        problems.append("no fail_to_pass tests")
    return f2p, p2p, problems


def validate(task_dir: Path) -> dict:
    tag = build_image(task_dir)
    base, gold = collect_outcomes(task_dir, tag)
    f2p, p2p, problems = derive_lists(base, gold)
    tests = task_dir / "tests"
    (tests / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1) + "\n")
    (tests / "pass_to_pass.json").write_text(json.dumps(p2p, indent=1) + "\n")
    return {"task": task_dir.name, "f2p": len(f2p), "p2p": len(p2p), "problems": problems}


if __name__ == "__main__":
    report = validate(Path(sys.argv[1]))
    print(json.dumps(report, indent=2))
    sys.exit(1 if report["problems"] else 0)
