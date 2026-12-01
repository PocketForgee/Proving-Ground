"""Run Harbor's validation matrix on a task: lint, nop (expect 0.0), oracle (expect 1.0)."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from env import ROOT

EXPECTED = {"nop": 0.0, "oracle": 1.0}
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def _reward(job_dir: Path):
    rewards = [p.read_text().strip() for p in job_dir.rglob("verifier/reward.txt")]
    if len(rewards) != 1:
        return None
    try:
        return float(rewards[0])
    except ValueError:
        return None


def check(task_dir: Path, jobs_root: Path = ROOT / "evidence" / "jobs") -> dict:
    lint = subprocess.run(["harbor", "lint", str(task_dir)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    result = {"task": task_dir.name, "lint_ok": lint.returncode == 0,
              "lint": (lint.stdout + lint.stderr).strip()[-500:]}
    for agent, expected in EXPECTED.items():
        job_name = f"{task_dir.name}__{agent}"
        job_dir = jobs_root / job_name
        shutil.rmtree(job_dir, ignore_errors=True)
        subprocess.run(
            ["harbor", "run", "-p", str(task_dir), "-a", agent, "-k", "1",
             "-o", str(jobs_root), "--job-name", job_name, "--no-delete", "-y", "-q"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV,
        )
        reward = _reward(job_dir)
        grading = next(job_dir.rglob("verifier/grading.json"), None)
        result[agent] = {
            "reward": reward, "expected": expected, "ok": reward == expected,
            "grading": json.loads(grading.read_text()) if grading else None,
        }
    result["ok"] = result["lint_ok"] and all(result[a]["ok"] for a in EXPECTED)
    return result


if __name__ == "__main__":
    r = check(Path(sys.argv[1]))
    print(json.dumps({k: (v if not isinstance(v, dict) else {x: v[x] for x in ("reward", "ok")})
                      for k, v in r.items() if k != "lint"}, indent=1))
    sys.exit(0 if r["ok"] else 1)
