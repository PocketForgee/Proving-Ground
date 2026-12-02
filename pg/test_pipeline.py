"""Unit tests for the pipeline's own deterministic logic. Run: python -m pytest pg -q"""

import subprocess

from generate import apply_edits, parse_answer, static_checks
from validate import derive_lists

RAW = """<instruction_md>
# T
## Requirements
- **R1.** x
</instruction_md>
<edit file="src/click/a.py">
<search>
old()
</search>
<replace>
new()
</replace>
</edit>
<tests_py>
def test_r1_x():
    assert True
</tests_py>"""


def test_parse_answer():
    a = parse_answer(RAW)
    assert a["edits"] == [{"file": "src/click/a.py", "search": "old()", "replace": "new()"}]
    assert a["tests_py"].startswith("def test_r1_x")
    assert static_checks(a) == []


def test_static_checks_traceability():
    a = parse_answer(RAW.replace("def test_r1_x", "def test_r2_x"))
    problems = static_checks(a)
    assert any("without a test" in p for p in problems)
    assert any("not in the instruction" in p for p in problems)


def test_apply_edits(tmp_path):
    (tmp_path / "src/click").mkdir(parents=True)
    (tmp_path / "src/click/a.py").write_text("x = 1\nold()  \n")
    assert apply_edits(tmp_path, [{"file": "src/click/a.py", "search": "old()", "replace": "new()"}]) == []
    assert "new()" in (tmp_path / "src/click/a.py").read_text()
    assert apply_edits(tmp_path, [{"file": "../evil.py", "search": "", "replace": ""}])
    assert apply_edits(tmp_path, [{"file": "src/click/a.py", "search": "nope", "replace": ""}])


def test_derive_lists():
    base = {"tests/test_a.py::t": "passed", "tests/test_pg_x.py::t1": "failed", "tests/test_b.py::s": "skipped"}
    gold = {"tests/test_a.py::t": "passed", "tests/test_pg_x.py::t1": "passed", "tests/test_b.py::s": "skipped"}
    f2p, p2p, problems = derive_lists(base, gold)
    assert f2p == ["tests/test_pg_x.py::t1"]
    assert p2p == ["tests/test_a.py::t"]  # skipped tests are not regressions
    assert problems == []
    # A feature test passing at base (unchanged default) becomes a regression guard.
    base2 = {**base, "tests/test_pg_x.py::t2": "passed"}
    gold2 = {**gold, "tests/test_pg_x.py::t2": "passed"}
    f2p, p2p, problems = derive_lists(base2, gold2)
    assert "tests/test_pg_x.py::t2" in p2p and problems == []
    _, _, problems = derive_lists(base, {**gold, "tests/test_pg_x.py::t1": "failed"})
    assert any("fails with solution" in p for p in problems)


def test_mock_backend_dispatch(monkeypatch):
    import llm
    from generate import PROMPT, REPAIR

    monkeypatch.setenv("PG_LLM", "mock")
    text, model = llm.complete("Propose 12 NEW feature ideas for Click.")
    assert model == llm.MOCK_MODEL and '"ideas"' in text
    ask = PROMPT.format(axis="new-input-parsing", title="Add a ByteSize parameter type",
                        summary="s", golden_instruction="", golden_tests="", sources="",
                        base_tag="8.5.1")
    first, _ = llm.complete(ask)
    assert "from decimal import Decimal\nfrom gettext" in first  # scripted defect
    fixed, _ = llm.complete(REPAIR.format(problems="p", log="l", previous=first)
                            + "\n\nORIGINAL TASK REQUEST:\n" + ask)
    assert fixed != first and static_checks(parse_answer(fixed)) == []


def test_traceability_multi_requirement_names():
    a = parse_answer(RAW.replace("def test_r1_x", "def test_r1_and_r2_x").replace(
        "- **R1.** x", "- **R1.** x\n- **R2.** y"))
    assert static_checks(a) == []
