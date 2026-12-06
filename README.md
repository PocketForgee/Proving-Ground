<div align="center">

# Proving Ground

### **A task factory that only ships tasks it can prove.**

Turns the `pallets/click` library into AI coding benchmark tasks for **Harbor 0.25**.
Every task is validated in Docker with the network off, graded by Harbor,
and attacked by a prover before it ships.

<br />

[![Track 1](https://img.shields.io/badge/Innodata_AI_Hackathon-Track_1-EDCB8A?style=for-the-badge&labelColor=2B2838)](docs/TECHNICAL.md)
[![Harbor](https://img.shields.io/badge/Harbor_matrix-10%2F10-BBD2AE?style=for-the-badge&labelColor=2B2838)](evidence/report.html)
[![Cost](https://img.shields.io/badge/cost_to_rerun-%E2%82%B90-C9BCE6?style=for-the-badge&labelColor=2B2838)](#-quick-start)

<br />

![Python](https://img.shields.io/badge/Python_3.12-000?style=flat-square&logo=python&logoColor=FFD43B)
![Docker](https://img.shields.io/badge/Docker-000?style=flat-square&logo=docker&logoColor=2496ED)
![Harbor](https://img.shields.io/badge/Harbor_0.25-000?style=flat-square)
![pytest](https://img.shields.io/badge/pytest_9-000?style=flat-square&logo=pytest&logoColor=0A9EDC)
![Click](https://img.shields.io/badge/Click_8.5.1-000?style=flat-square)
![Gemini](https://img.shields.io/badge/Gemini_free_tier-000?style=flat-square&logo=googlegemini&logoColor=8E75B2)

<br />

<img src="docs/thumbnail/Proving_Ground_thumbnail.png" width="880" alt="Proving Ground: who checks the AI's coding tasks?" />

</div>

<br />

---

## ✦ Why it exists

Every AI coding benchmark is a pile of tasks: a feature request, a hidden test suite and a
reference solution. A generated task can look perfect and still measure nothing. Ask a model
for a new Enum `Choice` type and it forgets that Click's `Choice` has accepted enums since 8.2.
That task is a lookup, not engineering.

Proving Ground is built the other way round. **Nothing ships on a model's word.** Every
outcome a task claims is measured in Docker and graded by Harbor, and then the task is attacked
by a prover that needs no model at all.

> **Mock model disclosure.** The submitted run uses the deterministic **mock model**
> backend (`pg/mock/`). It returns hand-authored answers, written with Claude Code, in
> place of LLM calls, so anyone can reproduce the run offline without an API key.
> Everything after the model call is real: Docker, Harbor, mutation testing and agents.
> Add a free `GEMINI_API_KEY` and use `--llm live` to generate with a real model.

<br />

## ✦ By the numbers

| | |
|---|---|
| **48,984** | test executions certify the 5 tasks |
| **12,171** | regression tests guard every reward |
| **10/10** | Harbor runs exactly as expected (nop 0.0, oracle 1.0) |
| **75/75** | hidden tests fail at the base commit and pass with the reference patch |
| **26/26** | requirements traced to a named hidden test |
| **47** | hidden test functions across the tasks |
| **27/27** | mutants killed on the deep-dive task (`option-conflicts-with`) |
| **₹0** | to rerun: one command, no API key |

<br />

## ✦ Features

| | |
|---|---|
| 🗺️ **API map** | An AST pass maps Click's public API, so ideas are grounded in real modules, never bug fixes. |
| 💡 **Five behaviour axes** | Ideas are spread over input parsing, cross-parameter rules, output rendering, behaviour changes and command lifecycle. |
| 🚧 **Two novelty gates** | A critic must quote Click's upstream `CHANGES.md` as evidence, then `git grep` searches the base commit and upstream `main` for every new name. |
| 📝 **Traced requirements** | Each instruction lists requirements R1..Rn, and every one has a hidden test named after it. |
| 🩹 **Real patches** | The reference solution is produced by `git diff`, so it always applies. |
| 🐳 **Offline proof** | The full Click suite runs in Docker with `--network none`, at the base commit and with the patch. Outcomes are measured, never guessed. |
| ⚓ **Harbor grading** | A separate verifier applies the agent's patch to a clean checkout. Empty patch scores 0.0, reference scores 1.0. |
| 🧪 **Model-free prover** | AST mutants of the solution, plus scripted nop, oracle, partial and saboteur agents graded through the task's own verifier. |
| 📊 **Evidence report** | Every number is read from `evidence/` by `pg/report.py`, as HTML and PDF. |

<br />

## ✦ Screens

<table>
<tr>
<td width="50%"><img src="docs/deck/preview/s04.png" alt="Pipeline" /><br /><sub><b>Pipeline</b>: from API map to Harbor</sub></td>
<td width="50%"><img src="docs/deck/preview/s06.png" alt="Novelty gates" /><br /><sub><b>Novelty</b>: look-alike ideas blocked before code</sub></td>
</tr>
<tr>
<td><img src="docs/deck/preview/s07.png" alt="Inside a task" /><br /><sub><b>Inside a task</b>: instruction, tests, patch</sub></td>
<td><img src="docs/deck/preview/s08.png" alt="Validation" /><br /><sub><b>Validation</b>: Docker, network off</sub></td>
</tr>
<tr>
<td><img src="docs/deck/preview/s10.png" alt="Prover" /><br /><sub><b>Prover</b>: trying to break a task</sub></td>
<td><img src="docs/deck/preview/s02.png" alt="By the numbers" /><br /><sub><b>Numbers</b>: nearly 50,000 test executions</sub></td>
</tr>
</table>

**More:** [evidence report](evidence/report.html) ([PDF](evidence/Proving_Ground_report.pdf)) ·
[pitch deck](docs/deck/index.html) ([PDF](docs/deck/Proving_Ground_deck.pdf), [PPTX](docs/deck/Proving_Ground_deck.pptx)) ·
[technical write-up](docs/TECHNICAL.md). The 3:20 walkthrough video is built from real repo
files by [`docs/video/build_video.py`](docs/video/build_video.py).

<br />

## ✦ Results (submitted run)

| Task | Axis | f2p | Harbor lint / nop / oracle |
|---|---|:--:|:--:|
| `byte-size-param-type` | new-input-parsing | 30 | ✓ / 0.0 / 1.0 |
| `option-conflicts-with` | cross-parameter-rules | 10 | ✓ / 0.0 / 1.0 |
| `command-examples-section` | output-rendering | 10 | ✓ / 0.0 / 1.0 |
| `path-allowed-extensions` | existing-behaviour-change | 16 | ✓ / 0.0 / 1.0 |
| `group-default-command` | command-lifecycle | 9 | ✓ / 0.0 / 1.0 |

`tasks/click-duration-type` is the hand-written reference task used as a style example in the
generation prompt. `samples/live-gemini/` holds a task generated live by `gemini-3.5-flash`,
which also passes Harbor.

<br />

## ✦ Architecture

```
   pallets/click @ cf19179 (8.5.1)
               │
               ▼
   ┌───────────────────────────┐      ┌──────────────────────────────┐
   │  pg/mine.py   API map     │      │  LLM layer  pg/llm.py        │
   │  (AST, no model)          │─────▶│  mock (default, offline)     │
   └───────────────────────────┘      │  Gemini free tier (live)     │
                                      └──────────────┬───────────────┘
                                                     ▼
   ┌──────────────────────────────────────────────────────────────────┐
   │  pg/ideate.py    ideas over 5 axes · changelog critic · git grep │
   │  pg/generate.py  instruction · hidden tests · patch (git diff)   │
   └──────────────────────────────┬───────────────────────────────────┘
                                  ▼
   ┌──────────────────────────────────────────────────────────────────┐
   │  pg/validate.py      Docker --network none, full Click suite     │
   │  pg/harbor_check.py  harbor lint · nop 0.0 · oracle 1.0          │
   │  pg/prove.py         mutants · partial · saboteur · repeat check │
   │                    ── no model past this line ──                 │
   └──────────────────────────────┬───────────────────────────────────┘
                                  ▼
                 tasks/<slug>/   +   evidence/report.html
```

**Grading.** The agent's code changes are collected as a patch (`tests/` excluded), applied to
a fresh checkout in a separate verifier container and graded. Reward is **0.0 if any
pass_to_pass test breaks**, otherwise the share of fail_to_pass tests that pass.

<br />

## ✦ Quick start

Needs Docker (running), Python 3.12+, Git and Harbor 0.25.x
(`uv tool install "harbor==0.25.0"` or `pip install "harbor==0.25.0"`).

```bash
git clone https://github.com/pallets/click.git workspace/click
git -C workspace/click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1   # click 8.5.1

python pg/run.py --llm mock      # ideate -> critic -> generate -> validate -> Harbor
python pg/prove.py               # mutation testing, scripted agents, upstream check, repeat check
python pg/report.py --pdf        # evidence/report.html + PDF
```

<details>
<summary><b>Live generation with a real model</b></summary>

<br />

Free key from aistudio.google.com:

```bash
cp .env.example .env             # set GEMINI_API_KEY
python pg/run.py --llm live
PG_REPLAY=1 python pg/run.py --llm live   # replay a recorded live run from cache/
```

</details>

<details>
<summary><b>Single steps</b></summary>

<br />

| Command | What it does |
|---|---|
| `python pg/validate.py tasks/<task>` | Derive fail_to_pass / pass_to_pass in Docker |
| `python pg/harbor_check.py tasks/<task>` | harbor lint + nop (0.0) + oracle (1.0) |
| `python pg/prove.py <task>` | Prove one task |
| `harbor run -p tasks/<task> -a oracle -k 1 -o jobs --no-delete -y` | Run Harbor directly |
| `python -m pytest pg/test_pipeline.py -q` | Unit tests of the pipeline itself |

</details>

<details>
<summary><b>Pipeline stages</b></summary>

<br />

| Stage | File | Uses model |
|---|---|:--:|
| Mine the API map (AST) | `pg/mine.py` | no |
| Ideate, novelty critic, leak check, diversity selection | `pg/ideate.py` | yes |
| Generate instruction, patch, tests; feedback loop | `pg/generate.py` | yes |
| Derive fail_to_pass / pass_to_pass (network off) | `pg/validate.py` | no |
| Harbor lint, nop, oracle | `pg/harbor_check.py` | no |
| Mutation testing, nop/oracle/partial/saboteur agents, upstream, repeat | `pg/prove.py` | no |
| Evidence report | `pg/report.py` | no |

</details>

<br />

## ✦ Task package

```
tasks/<slug>/
├── instruction.md          the only file the agent sees (requirements R1..Rn)
├── task.toml               repo, base_commit, license, axis, generator model
├── environment/Dockerfile  click at base_commit, digest-pinned image, pinned pytest
├── solution/               solution.patch + solve.sh (oracle)
└── tests/                  test.sh, grade.py, fail_to_pass.json, pass_to_pass.json, feature/
```

<br />

## ✦ Project layout

```
├── pg/              the factory: mine, ideate, generate, validate, harbor_check, prove, report
│   ├── mock/        deterministic mock model answers (disclosed above)
│   └── templates/   Dockerfile, outcome collector, grader and mutation helper
├── tasks/           the 5 shipped tasks + click-duration-type style example
├── evidence/        run summary, proof data, Harbor job logs, report (HTML + PDF)
├── samples/         a task generated live by Gemini
└── docs/            technical write-up, deck, video source, thumbnail, form fields
```

<br />

## ✦ Models and tools

| Role | What |
|---|---|
| Default LLM backend | Mock model `mock/scripted-fixtures` (deterministic, offline) |
| Live LLM backend | `gemini-3.5-flash`, fallbacks `gemini-3.8-flash`, `gemini-3.5-flash-lite` (free tier) |
| Coding assistant | Claude Code (Claude Opus 5.5) |
| Validation | Docker, Harbor 0.25.0, pytest 9.0.2 |
| Video | HyperFrames, Kokoro local text-to-speech |

Total cost: zero.

<br />

## ✦ License

Not yet licensed. All rights reserved. Click itself is BSD-3-Clause.

<br />

<div align="center">
<sub>Built by <a href="https://github.com/YashDave11">Yash Dave</a> for the Innodata AI Hackathon, Track 1</sub>
<br /><br />
<b>Only ships what it can prove.</b>
</div>
