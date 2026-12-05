# hack2skill form fields

Each field is at most 1024 characters. Character counts are checked by `python docs/check_form.py`.

## Prototype Brief

Proving Ground is a task factory that turns pallets/click 8.5.1 into Harbor 0.25 feature tasks and ships only tasks it can prove. One command (python pg/run.py) maps Click's public API, asks a model for feature ideas across 5 behaviour axes, and blocks look-alikes with two novelty gates: a changelog critic that must quote evidence, and git grep on the base commit and upstream main. Each task gets an instruction with numbered requirements, hidden tests named after each requirement, and a reference patch made by git diff. Docker, with the network off, runs the full Click suite at base and with the patch; Harbor then grades nop (0.0) and oracle (1.0) with a separate verifier. A prover mutates the solution and runs scripted agents. Result: 5 tasks, 48,984 test executions, 12,171 regression tests, 10/10 Harbor runs, 75/75 fail-to-pass, 26/26 requirements traced, 27/27 mutants killed, zero cost. The submitted run uses a disclosed deterministic mock model; add a free Gemini key and --llm live for a real one.

## Technology Stack

Python 3.12 (stdlib only: ast, subprocess, urllib, hashlib) for the pipeline. Harbor 0.25.0 task format (schema 1.4, separate verifier container, collect hook) with harbor lint and harbor run (nop, oracle). Docker Desktop with a digest-pinned python:3.12-slim image; all validation runs with --network none. pytest 9.0.2 plus a custom pytest plugin that records per-test outcomes, and a grader implementing the reward spec (any pass_to_pass failure gives 0, else fraction of fail_to_pass passing). Custom AST mutation engine (10 operators) applied only to lines the reference patch adds. LLM layer with two backends: deterministic mock model (default, offline) and Google Gemini 3.5 Flash free tier (live), with a content-addressed response cache for replay. Static HTML evidence report. Claude Code (Claude Opus 5.5) used as the coding assistant. Target repo: pallets/click at cf19179e8e2fd54c601378cec9e0d21bb12b6fb1.

## Challenges

Harbor on Windows Docker cannot switch network policy per phase, so offline grading is proven separately by running the verifier with --network none. LLM answers with code inside JSON broke on escaping, so we moved to a tagged search/replace format turned into patches with git diff. Click's own regression suite (2,434 tests, including an import-weight test) rejected a first reference implementation that imported decimal at module load; the repair loop fixed it. Free-tier quotas (20 requests/day) made live generation fragile, which led to the replay cache and the deterministic mock backend.
