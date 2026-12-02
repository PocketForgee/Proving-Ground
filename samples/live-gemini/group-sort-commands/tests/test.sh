#!/bin/bash
# Verifier (separate container, fresh repo at base_commit):
#   1. apply the agent's code changes (tests/ excluded, collected as a patch)
#   2. add the hidden feature tests
#   3. run the whole suite once and grade fail_to_pass / pass_to_pass
# Writes /logs/verifier/reward.txt.
set -u
mkdir -p /logs/verifier
cd /app

PATCH=/logs/artifacts/agent.patch
if [ -s "$PATCH" ]; then
  if ! git apply --whitespace=nowarn "$PATCH" > /logs/verifier/apply.log 2>&1; then
    echo "agent patch did not apply" | tee -a /logs/verifier/apply.log
    echo 0.0 > /logs/verifier/reward.txt
    exit 0
  fi
fi

cp /tests/feature/*.py /app/tests/

PG_RESULTS=/logs/verifier/results.json PYTHONPATH=/tests \
  python -m pytest -p pg_collect -p no:cacheprovider -q -rN tests \
  > /logs/verifier/pytest.log 2>&1
tail -n 1 /logs/verifier/pytest.log

python /tests/grade.py /tests /logs/verifier/results.json /logs/verifier \
  || echo 0.0 > /logs/verifier/reward.txt
