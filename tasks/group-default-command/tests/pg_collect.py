"""pytest plugin: write one JSON line per test (nodeid, outcome) to $PG_RESULTS."""

import json
import os

_results = {}


def pytest_runtest_logreport(report):
    # A test fails if any phase fails; it passes only if its call phase passes.
    if report.failed:
        _results[report.nodeid] = "failed"
    elif report.when == "call" and report.passed:
        _results.setdefault(report.nodeid, "passed")
    elif report.skipped:
        _results.setdefault(report.nodeid, "skipped")


def pytest_sessionfinish(session):
    with open(os.environ.get("PG_RESULTS", "/tmp/pg_results.json"), "w") as f:
        json.dump(_results, f, indent=0, sort_keys=True)
