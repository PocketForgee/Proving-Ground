"""Generate one task package from a feature idea, with a verify-and-repair loop.

LLM output: instruction.md (requirements R1..Rn), code edits as exact
search/replace blocks (applied and turned into a git patch here, so the patch
always applies), and hidden pytest tests named test_r<N>_*.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

from env import ROOT, WORK
from llm import LLMError, complete
from validate import validate

TEMPLATES = Path(__file__).parent / "templates"
GOLDEN = ROOT / "tasks" / "click-duration-type"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
BASE_TAG = "8.5.1"
MAX_ATTEMPTS = 4

SYSTEM = (
    "You are a senior maintainer of the Python library Click writing a benchmark task: "
    "a realistic feature request, its reference implementation, and hidden tests that "
    "decide whether another engineer implemented it. Answer in the exact tagged format asked."
)

PROMPT = """Write a complete benchmark task for this Click feature.

FEATURE ({axis}): {title}
{summary}

=== Example of a finished task (style reference only; different feature) ===
--- instruction.md ---
{golden_instruction}
--- hidden tests ---
{golden_tests}
=== end example ===

=== Current source of the files you may edit (Click {base_tag}) ===
{sources}
=== end source ===

Produce three parts:
1. INSTRUCTION: a GitHub-issue style request. Title line, 1-2 sentence motivation, then
   "## Requirements" with numbered bullets **R1.**, **R2.**, ... Each requirement states exact,
   observable behaviour (names, signatures, defaults, exact error messages, exit codes).
   Everything the tests check MUST be stated in a requirement. Do not mention tests or files.
2. EDITS: the reference implementation as search/replace edits. SEARCH must be an exact,
   unique snippet copied from the source above (include a few surrounding lines); REPLACE
   is the new text. To add a new file leave SEARCH empty and put the full file in REPLACE.
   Follow Click's code style. Export new public names from src/click/__init__.py if relevant.
3. TESTS: one pytest module. Every test function is named test_r<N>_<what> where N is the
   requirement it checks; every requirement has at least one test. Use only pytest, click,
   click.testing.CliRunner and the standard library. No network, no sleeps, no real terminal.
   Each test must FAIL on unmodified Click and PASS with your implementation. Test edge cases
   and error paths, not just the happy path.

Answer in exactly this format (raw text, no JSON, no markdown fences), with one <edit> block per edit:
<instruction_md>
...markdown...
</instruction_md>
<edit file="src/click/....py">
<search>
...exact existing code...
</search>
<replace>
...new code...
</replace>
</edit>
<tests_py>
...python...
</tests_py>"""

REPAIR = """Your previous answer for this task failed validation.

PROBLEMS:
{problems}

LOG EXCERPT:
{log}

PREVIOUS ANSWER:
{previous}

Return the full corrected answer in the same tagged format. Edits are applied to the ORIGINAL unmodified
source, so include every edit, not only the changed ones. Fix the implementation, tests or
instruction as needed, keeping instruction and tests consistent."""


def _tag(raw: str, name: str) -> str:
    m = re.search(rf"<{name}>\n?(.*?)\n?</{name}>", raw, re.S)
    return m.group(1) if m else ""


def parse_answer(raw: str) -> dict:
    """Parse the tagged answer format into {instruction_md, edits, tests_py}."""
    edits = [
        {"file": f, "search": _tag(body, "search"), "replace": _tag(body, "replace")}
        for f, body in re.findall(r'<edit file="([^"]+)">(.*?)</edit>', raw, re.S)
    ]
    return {"instruction_md": _tag(raw, "instruction_md"), "edits": edits,
            "tests_py": _tag(raw, "tests_py")}


def _git(repo: Path, *args, check=True) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=check
    ).stdout


def reset(repo: Path) -> None:
    _git(repo, "checkout", "--quiet", "--", ".")
    _git(repo, "clean", "-fdq", "--", "src")


def _norm(s: str) -> str:
    return "\n".join(line.rstrip() for line in s.strip("\n").splitlines())


def apply_edits(repo: Path, edits: list[dict]) -> list[str]:
    """Apply search/replace edits to the repo. Returns problems (empty = ok)."""
    problems = []
    for i, e in enumerate(edits):
        rel = e.get("file", "")
        if not rel.startswith("src/click/") or ".." in rel:
            problems.append(f"edit {i}: file must be under src/click/: {rel!r}")
            continue
        path = repo / rel
        search, replace = e.get("search", ""), e.get("replace", "")
        if not search:
            if path.exists():
                problems.append(f"edit {i}: empty search but {rel} exists")
                continue
            path.write_text(replace.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
            continue
        if not path.exists():
            problems.append(f"edit {i}: {rel} does not exist")
            continue
        text = path.read_text(encoding="utf-8")
        if text.count(search) == 1:
            text = text.replace(search, replace)
        else:
            # Tolerate trailing-whitespace / blank-edge differences.
            norm_text, norm_search = _norm(text), _norm(search)
            if norm_text.count(norm_search) != 1:
                found = "not found" if norm_search not in norm_text else "not unique"
                problems.append(f"edit {i}: search text {found} in {rel}: {search[:120]!r}")
                continue
            text = norm_text.replace(norm_search, _norm(replace)) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
    return problems


def static_checks(answer: dict) -> list[str]:
    problems = []
    tests = answer.get("tests_py", "")
    try:
        compile(tests, "tests_py", "exec")
    except SyntaxError as e:
        return [f"tests_py has a syntax error: {e}"]
    reqs = {int(n) for n in re.findall(r"\*\*R(\d+)\.\*\*", answer.get("instruction_md", ""))}
    tested = {
        int(n)
        for name in re.findall(r"def (test_r\w+)\(", tests)
        for n in re.findall(r"(?:^test_|_)r(\d+)(?=_|$)", name)
    }
    if not reqs:
        problems.append("instruction_md has no **R1.** style requirements")
    if missing := sorted(reqs - tested):
        problems.append(f"requirements without a test: {['R%d' % n for n in missing]}")
    if unknown := sorted(tested - reqs):
        problems.append(f"tests for requirements not in the instruction: {['R%d' % n for n in unknown]}")
    if re.search(r"\b(requests|urllib|socket|http\.client|time\.sleep)\b", tests):
        problems.append("tests must not use network or sleep")
    return problems


def write_package(task_dir: Path, idea: dict, answer: dict, patch: str, model: str, attempts: int):
    if task_dir.exists():
        shutil.rmtree(task_dir)
    for d in ("environment", "solution", "tests/feature"):
        (task_dir / d).mkdir(parents=True)

    def put(rel, text):
        (task_dir / rel).write_text(text, encoding="utf-8", newline="\n")

    put("instruction.md", answer["instruction_md"].strip() + "\n")
    put("solution/solution.patch", patch)
    put(f"tests/feature/test_pg_{idea['slug'].replace('-', '_')}.py", answer["tests_py"].strip() + "\n")
    put("environment/Dockerfile",
        (TEMPLATES / "environment.Dockerfile").read_text().replace("{base_commit}", BASE_COMMIT))
    for name in ("test.sh", "grade.py", "pg_collect.py"):
        put(f"tests/{name}", (TEMPLATES / name).read_text())
    put("solution/solve.sh", (TEMPLATES / "solve.sh").read_text())
    put("task.toml", (TEMPLATES / "task.toml").read_text().format(
        slug=idea["slug"], title_json=json.dumps(idea["title"]), axis=idea["axis"],
        base_commit=BASE_COMMIT, base_tag=BASE_TAG, model=model, attempts=attempts,
    ))


def _log_excerpt(task_name: str, limit: int = 6000) -> str:
    log = WORK / task_name / "gold.log"
    if not log.exists():
        return "(no log)"
    text = log.read_text(errors="replace")
    start = text.find("= FAILURES =")
    text = (text[start:] if start >= 0 else text)[-limit:]
    # Strip run-to-run noise so repair prompts (and the replay cache) are deterministic.
    text = re.sub(r" in \d+\.\d+s", " in Xs", text)
    return re.sub(r"0x[0-9a-fA-F]+", "0x?", text)


def build_task(repo: Path, idea: dict, out_root: Path) -> dict:
    """Generate, validate and repair one task. Returns a report dict."""
    sources = "\n\n".join(
        f"--- {f} ---\n{(repo / f).read_text(encoding='utf-8')}"
        for f in dict.fromkeys(idea["files"] + ["src/click/__init__.py"])
        if (repo / f).exists()
    )
    golden_tests = next((GOLDEN / "tests" / "feature").glob("*.py")).read_text()
    prompt = PROMPT.format(
        axis=idea["axis"], title=idea["title"], summary=idea["summary"], base_tag=BASE_TAG,
        golden_instruction=(GOLDEN / "instruction.md").read_text(),
        golden_tests=golden_tests, sources=sources,
    )
    # Build in staging; only a fully validated task replaces the published one.
    task_dir = WORK / "staging" / idea["slug"]
    history = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            raw, model = complete(prompt, SYSTEM)
        except LLMError as e:
            history.append({"attempt": attempt, "problems": [str(e)[:500]]})
            continue
        answer = parse_answer(raw)
        reset(repo)
        problems = static_checks(answer) + apply_edits(repo, answer.get("edits", []))
        patch = _git(repo, "diff", "--binary")
        reset(repo)
        if not patch.strip() and not problems:
            problems.append("edits produced an empty patch")

        report = None
        if not problems:
            write_package(task_dir, idea, answer, patch, model, attempt)
            report = validate(task_dir)
            problems = report["problems"]
        history.append({"attempt": attempt, "model": model, "problems": problems[:20]})
        print(f"  attempt {attempt} ({model}): {'OK' if not problems else f'{len(problems)} problem(s)'}")
        if not problems:
            final = out_root / idea["slug"]
            if final.exists():
                shutil.rmtree(final)
            shutil.move(str(task_dir), str(final))
            return {"slug": idea["slug"], "ok": True, "attempts": attempt, "history": history, **report}

        prompt = REPAIR.format(
            problems="\n".join(f"- {p}" for p in problems[:20]),
            log=_log_excerpt(task_dir.name) if report else "(validation not reached)",
            previous=raw[:60000],
        ) + "\n\nORIGINAL TASK REQUEST:\n" + prompt
    if task_dir.exists():
        shutil.rmtree(task_dir)
    return {"slug": idea["slug"], "ok": False, "attempts": MAX_ATTEMPTS, "history": history}


if __name__ == "__main__":
    import sys

    ideas = json.loads((WORK / "ideas.json").read_text())
    slug = sys.argv[1]
    idea = next(i for i in ideas["ideas"] if i["slug"] == slug)
    result = build_task(ROOT / "workspace" / "click", idea, ROOT / "tasks")
    (WORK / f"build-{slug}.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({k: result[k] for k in ("slug", "ok", "attempts")}))
