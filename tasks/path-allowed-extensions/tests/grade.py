"""Compute the Harbor reward from pytest results.

reward = 0.0 if any pass_to_pass test did not pass,
         else (passed fail_to_pass tests) / (all fail_to_pass tests).
A test missing from the results counts as not passed.
"""

import json
import sys
from pathlib import Path

tests_dir = Path(sys.argv[1])
results = json.loads(Path(sys.argv[2]).read_text())
out_dir = Path(sys.argv[3])

f2p = json.loads((tests_dir / "fail_to_pass.json").read_text())
p2p = json.loads((tests_dir / "pass_to_pass.json").read_text())

f2p_passed = [t for t in f2p if results.get(t) == "passed"]
p2p_broken = [t for t in p2p if results.get(t) != "passed"]

reward = 0.0 if p2p_broken else len(f2p_passed) / len(f2p)

summary = {
    "reward": reward,
    "fail_to_pass": {"passed": len(f2p_passed), "total": len(f2p)},
    "pass_to_pass": {"broken": len(p2p_broken), "total": len(p2p)},
    "f2p_failed": [t for t in f2p if t not in f2p_passed],
    "p2p_broken": p2p_broken[:50],
}
(out_dir / "reward.txt").write_text(f"{reward}\n")
(out_dir / "grading.json").write_text(json.dumps(summary, indent=2))
print(json.dumps({k: summary[k] for k in ("reward", "fail_to_pass", "pass_to_pass")}))
