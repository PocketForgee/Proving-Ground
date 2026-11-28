#!/bin/bash
# Runs inside the task image with the task dir mounted at /task.
# Records per-test outcomes before and after the reference patch:
#   /out/base.json  (repo @ base_commit + hidden feature tests)
#   /out/gold.json  (same + solution.patch applied)
set -euo pipefail
cd /app
cp /task/tests/feature/*.py tests/

run() {
  PG_RESULTS="/out/$1.json" PYTHONPATH=/task/tests \
    python -m pytest -p pg_collect -p no:cacheprovider -q tests \
    > "/out/$1.log" 2>&1 || true
  tail -n 1 "/out/$1.log"
}

run base
git apply --whitespace=nowarn /task/solution/solution.patch
run gold
