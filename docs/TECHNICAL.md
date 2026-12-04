# Proving Ground â€“ technical document

Proving Ground is a task factory for **pallets/click 8.5.1**
(`base_commit = cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). It turns the codebase
into Harbor 0.25 feature tasks and then *proves* every task is sound before it ships.

## 1. Models and tools used (declaration)

| What | Used for | Notes |
|---|---|---|
| **Mock model** (`mock/scripted-fixtures`, `pg/mock/`) | Default LLM backend for the submitted run | Deterministic, hand-authored answers in the exact format the real model must return. Authored with Claude Code. Lets the pipeline run offline and reproduce byte-for-byte without API keys. **The 5 submitted tasks come from this backend.** |
| Google Gemini (`gemini-3.5-flash`, fallbacks `gemini-3.8-flash`, `gemini-3.5-flash-lite`) | Live LLM backend (`--llm live`) | Free tier. Used during development; one task generated live is kept in `samples/live-gemini/` with its Harbor evidence. |
| Claude Code (Claude Opus 5.5) | Coding assistant | Wrote the pipeline code, the mock fixtures, documentation, deck and video. |
| Docker Desktop, `python:3.12-slim` (digest-pinned) | Task environments, all validation | Validation runs with `--network none`. |
| Harbor 0.25.0 | `harbor lint`, `harbor run -a nop / -a oracle` | Official validation matrix. |
| pytest 9.0.2 | Test runner inside the tasks | |
| Python stdlib (`ast`, `urllib`, `hashlib`, â€¦) | Pipeline, mutation engine | No third-party Python packages in the pipeline. |

No paid API was used. Total spend: â‚¹0.

### About the mock model

The pipeline talks to the LLM through one function (`pg/llm.py: complete`). Two
backends implement it:

* `live`: real Gemini calls over REST, every response stored in a
  content-addressed cache (`cache/`), so a live run can be replayed with `PG_REPLAY=1`.
* `mock`: returns scripted answers from `pg/mock/` based on which pipeline stage the
  prompt is for (ideation, novelty critique, task generation, repair).

Two mock answers are deliberately scripted with a defect on the first attempt
(`*.attempt1.txt`): a top-level `decimal` import that breaks Click's
`test_light_imports` regression test, and a case-sensitive extension check that breaks
a feature test. The pipeline's validator catches both and its repair loop requests a
corrected answer, so the repair path is exercised on every run.

Everything after the LLM call is real and identical in both backends: patch
construction, Docker validation, Harbor runs, mutation testing, scripted agents,
upstream leak check and the report.

## 2. Pipeline

```
mine â”€â–º ideate â”€â–º novelty critic â”€â–º leak check â”€â–º select (1 per axis)
     â”€â–º generate â”€â–º static checks â”€â–º apply edits â”€â–º Docker validate â”€â–º repair loop
     â”€â–º Harbor lint + nop + oracle â”€â–º prove (mutation, agents, upstream, repeat) â”€â–º report
```

| Stage | Code | What it does |
|---|---|---|
| Mine | `pg/mine.py` | AST map of Click's public API (classes, methods, signatures) given to the model as grounding. |
| Ideate | `pg/ideate.py` | Model proposes features across 5 behaviour axes: new-input-parsing, cross-parameter-rules, output-rendering, existing-behaviour-change, command-lifecycle. |
| Novelty critic | `pg/ideate.py` | Second model pass compares each idea with upstream `CHANGES.md` (including unreleased work on `main`) and the API map. Duplicates are rejected with evidence. |
| Leak check | `pg/ideate.py` | `git grep -w` for each new public name on the base commit and on upstream `main`. |
| Select | `pg/ideate.py` | Deterministic: one idea per axis, distinct modules first. |
| Generate | `pg/generate.py` | Model returns instruction (requirements **R1â€¦Rn**), the reference implementation as exact search/replace edits, and hidden tests named `test_r<N>_â€¦`. Edits are applied to a clean checkout and turned into `solution.patch` with `git diff`, so the patch always applies. |
| Static checks | `pg/generate.py` | Tests compile; every requirement has a test and every test maps to a requirement (traceability); no network or sleep in tests. |
| Validate | `pg/validate.py` | Builds the task image, runs the full suite at base and with the patch inside `docker run --network none`. Derives `fail_to_pass` (feature tests failing at base, passing with the patch) and `pass_to_pass` (every test passing in both). Any broken regression invalidates the task. |
| Repair | `pg/generate.py` | Problems plus a normalised pytest failure excerpt go back to the model, up to 4 attempts. Tasks are built in a staging folder and published only when valid. |
| Harbor | `pg/harbor_check.py` | `harbor lint`, `harbor run -a nop` (must be 0.0), `harbor run -a oracle` (must be 1.0). |
| Prove | `pg/prove.py` | See section 4. |
| Report | `pg/report.py` | `evidence/report.html`. |

## 3. Task package

```
tasks/<slug>/
  instruction.md            GitHub-issue style request, requirements R1..Rn
  task.toml                 schema 1.4, base_commit, separate verifier
  environment/Dockerfile    python:3.12-slim@sha256 pin, click cloned at base_commit
  solution/solve.sh         git apply solution.patch
  solution/solution.patch
  tests/test.sh             verifier entry point
  tests/grade.py            reward = 0 if any p2p fails, else passed f2p / total f2p
  tests/pg_collect.py       pytest plugin writing per-test outcomes
  tests/fail_to_pass.json
  tests/pass_to_pass.json
  tests/feature/test_pg_<slug>.py   hidden tests
```

The verifier runs in a **separate container** (`environment_mode = "separate"`). A
collect hook saves the agent's code changes as a patch (tests excluded), and the verifier
applies it to a fresh checkout. The agent therefore never sees the hidden tests and cannot
change the existing tests. `harbor lint` passes with no warnings.

Reward follows the brief exactly: any `pass_to_pass` failure gives 0.0, otherwise the
fraction of `fail_to_pass` tests that pass.

## 4. Proof that tasks are sound (no model needed)

`python pg/prove.py` runs, per task and fully offline in Docker:

1. **Mutation testing.** An AST mutation engine (`pg/templates/mutate_inside.py`)
   mutates only the lines the reference solution added. Operators: negate comparison,
   swap and/or, swap arithmetic, drop `not`, flip booleans, int+1, empty string, negate
   `if`, `return None`, delete statement. Each mutant is graded with the hidden tests
   exactly like the verifier. A mutant is killed when its reward drops below 1.0. A
   control run checks that the un-mutated, re-printed source still scores 1.0.
2. **Scripted agents graded by the task's own `tests/test.sh`:**
   * nop (empty patch): must score 0.0.
   * oracle (reference patch): must score 1.0.
   * partial (the mutant whose reward is closest to 0.5): must score strictly
     between 0 and 1. This shows partial credit works.
   * saboteur (reference patch plus one broken existing behaviour, the `Error:` prefix
     of usage errors): must score 0.0. This shows the regression gate works.
3. **Upstream absence.** The hidden tests are run against upstream click `main`. No
   `fail_to_pass` test may pass, so the feature does not exist upstream.
4. **Repeatability.** The oracle is graded twice. The per-test result files must be
   byte-identical (SHA-256).

## 5. Reproduce

Requirements: Docker Desktop (or Docker Engine), Python 3.12+, Harbor 0.25
(`uv tool install harbor==0.25.0`), git.

```bash
git clone <this repo> && cd <repo>
git clone https://github.com/pallets/click.git workspace/click
git -C workspace/click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

python pg/run.py --llm mock      # ideate -> generate -> validate -> repair -> Harbor
python pg/prove.py               # mutation, agents, upstream, repeat
python pg/report.py --pdf        # evidence/report.html + PDF

# validate one task by hand
harbor run -p tasks/byte-size-param-type -a oracle -k 1 -o jobs --no-delete -y
```

Live generation with a real model: put `GEMINI_API_KEY=...` in `.env` (free key from
aistudio.google.com) and run `python pg/run.py --llm live`.
