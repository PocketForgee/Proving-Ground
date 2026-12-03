"""Prove each task is sound, without any model. Runs everything offline in Docker.

For every task:
  1. mutation  - mutate the lines the reference solution added; hidden tests must
                 catch the mutants (mutation score).
  2. agents    - scripted agents graded by the task's real verifier (tests/test.sh):
                 nop -> 0.0, oracle -> 1.0, partial (a surviving-half mutant) -> 0<r<1,
                 saboteur (full solution + one broken existing behaviour) -> 0.0.
  3. upstream  - hidden feature tests run on upstream click main: none may pass,
                 so the feature does not already exist upstream.
  4. repeat    - the oracle is graded twice; per-test results must be identical.

Usage: python pg/prove.py [task ...]     (default: every task in tasks/)
Writes evidence/proof/<task>.json and evidence/proof/summary.json.
"""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from env import ROOT, WORK
from generate import BASE_COMMIT, reset
from validate import build_image

TEMPLATES = Path(__file__).parent / "templates"
REPO = ROOT / "workspace" / "click"
OUT = ROOT / "evidence" / "proof"
SABOTAGE = ("src/click/exceptions.py", '_("Error: {message}")', '_("Failure: {message}")')


def docker(tag: str, mounts: dict, *cmd: str) -> subprocess.CompletedProcess:
    args = ["docker", "run", "--rm", "--network", "none"]
    for host, (target, mode) in mounts.items():
        args += ["-v", f"{Path(host).resolve()}:{target}:{mode}"]
    return subprocess.run([*args, tag, *cmd], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def sabotage_patch(task: Path) -> str:
    """Reference solution plus one deliberate regression in existing behaviour."""
    reset(REPO)
    subprocess.run(["git", "-C", str(REPO), "apply", "--whitespace=nowarn",
                    str(task / "solution" / "solution.patch")], check=True)
    path = REPO / SABOTAGE[0]
    text = path.read_text(encoding="utf-8")
    assert SABOTAGE[1] in text
    path.write_text(text.replace(SABOTAGE[1], SABOTAGE[2], 1), encoding="utf-8", newline="\n")
    patch = subprocess.run(["git", "-C", str(REPO), "diff", "--binary"],
                           capture_output=True, text=True, encoding="utf-8").stdout
    reset(REPO)
    return patch


def grade_agent(task: Path, tag: str, name: str, patch: str) -> dict:
    """Grade a patch with the task's own verifier script, as Harbor does."""
    d = WORK / task.name / "agents" / name
    shutil.rmtree(d, ignore_errors=True)
    (d / "artifacts").mkdir(parents=True)
    (d / "verifier").mkdir()
    (d / "artifacts" / "agent.patch").write_text(patch, encoding="utf-8", newline="\n")
    docker(tag, {task / "tests": ("/tests", "ro"), d / "artifacts": ("/logs/artifacts", "ro"),
                 d / "verifier": ("/logs/verifier", "rw")}, "bash", "/tests/test.sh")
    reward_file = d / "verifier" / "reward.txt"
    grading = d / "verifier" / "grading.json"
    results = d / "verifier" / "results.json"
    return {
        "reward": float(reward_file.read_text().strip()) if reward_file.exists() else None,
        "grading": json.loads(grading.read_text()) if grading.exists() else None,
        "results_sha256": hashlib.sha256(results.read_bytes()).hexdigest() if results.exists() else None,
    }


def upstream_check(task: Path, tag: str) -> dict:
    script = ("cd /app && git checkout -q origin/main && git rev-parse HEAD && "
              "cp /task/tests/feature/*.py tests/ && PG_RESULTS=/tmp/r.json PYTHONPATH=/task/tests "
              "python -m pytest -p pg_collect -p no:cacheprovider -q tests/test_pg_*.py >/dev/null 2>&1; "
              "cat /tmp/r.json")
    r = docker(tag, {task: ("/task", "ro")}, "bash", "-c", script)
    lines = r.stdout.strip().splitlines()
    try:
        outcomes = json.loads("\n".join(lines[1:]))
    except json.JSONDecodeError:
        return {"ok": False, "error": (r.stdout + r.stderr)[-500:]}
    f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text())
    passing = [t for t in f2p if outcomes.get(t) == "passed"]
    return {"ok": not passing, "upstream_commit": lines[0], "f2p": len(f2p),
            "f2p_passing_upstream": passing}


def prove(task: Path, max_mutants: int = 60) -> dict:
    tag = build_image(task)
    out = WORK / task.name / "mutation"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    r = docker(tag, {task: ("/task", "ro"), out: ("/out", "rw"),
                     TEMPLATES / "mutate_inside.py": ("/pg/mutate_inside.py", "ro")},
               "python", "/pg/mutate_inside.py", str(max_mutants))
    mutation = json.loads((out / "mutation.json").read_text()) if (out / "mutation.json").exists() \
        else {"error": (r.stdout + r.stderr)[-1000:]}

    patch = (task / "solution" / "solution.patch").read_text(encoding="utf-8")
    partial = (out / "partial.patch").read_text(encoding="utf-8") if (out / "partial.patch").exists() else None
    agents = {
        "nop": grade_agent(task, tag, "nop", ""),
        "oracle": grade_agent(task, tag, "oracle", patch),
        "saboteur": grade_agent(task, tag, "saboteur", sabotage_patch(task)),
    }
    if partial:
        agents["partial"] = grade_agent(task, tag, "partial", partial)
    repeat = grade_agent(task, tag, "oracle-repeat", patch)

    checks = {
        "nop_is_0": agents["nop"]["reward"] == 0.0,
        "oracle_is_1": agents["oracle"]["reward"] == 1.0,
        "saboteur_is_0": agents["saboteur"]["reward"] == 0.0,
        "partial_between": partial is None or 0.0 < (agents["partial"]["reward"] or 0) < 1.0,
        "mutation_score_ge_0.7": (mutation.get("score") or 0) >= 0.7,
        "unparse_baseline_1": mutation.get("unparse_baseline_reward") == 1.0,
        "upstream_absent": None,
        "repeatable": repeat["results_sha256"] is not None
        and repeat["results_sha256"] == agents["oracle"]["results_sha256"],
    }
    upstream = upstream_check(task, tag)
    checks["upstream_absent"] = upstream["ok"]
    report = {"task": task.name, "base_commit": BASE_COMMIT, "checks": checks,
              "ok": all(checks.values()), "mutation": mutation, "agents": agents,
              "upstream": upstream, "repeat_sha256": repeat["results_sha256"]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{task.name}.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.name for p in (ROOT / "tasks").iterdir() if p.is_dir())
    summary = []
    for name in names:
        rep = prove(ROOT / "tasks" / name)
        m, a = rep["mutation"], rep["agents"]
        line = {"task": name, "ok": rep["ok"], "mutation_score": m.get("score"),
                "mutants": m.get("mutants"), "rewards": {k: v["reward"] for k, v in a.items()},
                "upstream_absent": rep["checks"]["upstream_absent"],
                "repeatable": rep["checks"]["repeatable"],
                "failed": [k for k, v in rep["checks"].items() if not v]}
        summary.append(line)
        print(json.dumps(line))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
