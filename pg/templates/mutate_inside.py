"""Mutation testing of a task's reference solution. Runs inside the task image.

Applies /task/solution/solution.patch, then mutates only the lines the patch
added (AST operators below). Each mutant is graded by the hidden feature tests
exactly like the verifier does: reward = passed fail_to_pass tests / total.
A mutant is killed when its reward is below 1.0.

Writes /out/mutation.json and /out/partial.patch (the mutant whose reward is
closest to 0.5, used later as a "partial solution" agent).
"""

import ast
import copy
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_MUTANTS = int(sys.argv[1]) if len(sys.argv) > 1 else 60
APP = Path("/app")
F2P = json.loads(Path("/task/tests/fail_to_pass.json").read_text())

SWAP_CMP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt,
            ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In,
            ast.Is: ast.IsNot, ast.IsNot: ast.Is}
SWAP_BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
            ast.Pow: ast.Mult, ast.Mod: ast.FloorDiv, ast.FloorDiv: ast.Mult}


def sh(*cmd, **kw):
    return subprocess.run(cmd, cwd=APP, capture_output=True, text=True, **kw)


def added_lines() -> dict[str, set[int]]:
    """{file: {line numbers added by the solution patch}}."""
    out, current = {}, None
    for line in sh("git", "diff", "-U0").stdout.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("@@") and current and current.endswith(".py"):
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, count = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(current, set()).update(range(start, start + count))
    return out


def is_docstring(node, parents) -> bool:
    p = parents.get(node)
    return isinstance(p, ast.Expr) and isinstance(parents.get(p), (ast.FunctionDef, ast.ClassDef, ast.Module))


def sites(tree: ast.AST, lines: set[int]) -> list[tuple[int, str]]:
    """List (node_index, operator) mutation sites on added lines."""
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    nodes = list(ast.walk(tree))
    found = []
    for i, n in enumerate(nodes):
        if getattr(n, "lineno", None) not in lines:
            continue
        if isinstance(n, ast.Compare) and type(n.ops[0]) in SWAP_CMP:
            found.append((i, "negate-comparison"))
        elif isinstance(n, ast.BoolOp):
            found.append((i, "swap-and-or"))
        elif isinstance(n, ast.BinOp) and type(n.op) in SWAP_BIN:
            found.append((i, "swap-arithmetic"))
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            found.append((i, "drop-not"))
        elif isinstance(n, ast.Constant) and not is_docstring(n, parents):
            if isinstance(n.value, bool):
                found.append((i, "flip-bool"))
            elif isinstance(n.value, int):
                found.append((i, "int-plus-one"))
            elif isinstance(n.value, str) and n.value:
                found.append((i, "empty-string"))
        elif isinstance(n, ast.If):
            found.append((i, "negate-if"))
        elif isinstance(n, ast.Return) and n.value is not None:
            found.append((i, "return-none"))
        elif isinstance(n, (ast.Assign, ast.AugAssign)) or (
            isinstance(n, ast.Expr) and not isinstance(n.value, ast.Constant)
        ):
            found.append((i, "delete-statement"))
    return found


def mutate(tree: ast.AST, index: int, op: str) -> ast.AST:
    tree = copy.deepcopy(tree)
    n = list(ast.walk(tree))[index]
    if op == "negate-comparison":
        n.ops[0] = SWAP_CMP[type(n.ops[0])]()
    elif op == "swap-and-or":
        n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
    elif op == "swap-arithmetic":
        n.op = SWAP_BIN[type(n.op)]()
    elif op == "drop-not":
        n.op = ast.UAdd()  # +bool(x): same truthiness as x
        n.operand = ast.Call(ast.Name("bool", ast.Load()), [n.operand], [])
    elif op == "flip-bool":
        n.value = not n.value
    elif op == "int-plus-one":
        n.value += 1
    elif op == "empty-string":
        n.value = ""
    elif op == "negate-if":
        n.test = ast.UnaryOp(ast.Not(), n.test)
    elif op == "return-none":
        n.value = ast.Constant(None)
    elif op == "delete-statement":
        n.__class__ = ast.Pass
    return ast.fix_missing_locations(tree)


def grade() -> float:
    res = Path("/tmp/res.json")
    res.unlink(missing_ok=True)
    sh("python", "-m", "pytest", "-p", "pg_collect", "-p", "no:cacheprovider", "-q",
       *sorted({t.split("::")[0] for t in F2P}),
       env={**os.environ, "PG_RESULTS": str(res), "PYTHONPATH": "/task/tests"},
       timeout=120)
    if not res.exists():
        return 0.0
    outcomes = json.loads(res.read_text())
    return sum(outcomes.get(t) == "passed" for t in F2P) / len(F2P)


def main():
    sh("cp", *map(str, Path("/task/tests/feature").glob("*.py")), "tests/")
    sh("git", "apply", "--whitespace=nowarn", "/task/solution/solution.patch")
    changed = added_lines()
    originals = {f: (APP / f).read_text() for f in changed}

    # Unparsing must not change behaviour: the unmutated round-trip must score 1.0.
    for f, src in originals.items():
        (APP / f).write_text(ast.unparse(ast.parse(src)))
    baseline = grade()
    for f, src in originals.items():
        (APP / f).write_text(src)

    all_sites = [(f, i, op) for f, lines in changed.items()
                 for i, op in sites(ast.parse(originals[f]), lines)]
    step = max(1, len(all_sites) / MAX_MUTANTS)
    chosen = [all_sites[int(k * step)] for k in range(min(MAX_MUTANTS, len(all_sites)))]

    mutants, best = [], None
    for f, i, op in chosen:
        tree = ast.parse(originals[f])
        node = list(ast.walk(tree))[i]
        try:
            code = ast.unparse(mutate(tree, i, op))
            compile(code, f, "exec")
        except Exception:
            continue
        (APP / f).write_text(code)
        reward = grade()
        if 0 < reward < 1 and (best is None or abs(reward - 0.5) < abs(best[0] - 0.5)):
            best = (reward, sh("git", "diff", "--binary", "--", ".", ":(exclude)tests").stdout)
        (APP / f).write_text(originals[f])
        mutants.append({"file": f, "line": node.lineno, "operator": op,
                        "reward": round(reward, 4), "killed": reward < 1.0})

    killed = sum(m["killed"] for m in mutants)
    report = {"sites": len(all_sites), "mutants": len(mutants), "killed": killed,
              "survived": len(mutants) - killed,
              "score": round(killed / len(mutants), 4) if mutants else None,
              "unparse_baseline_reward": baseline, "f2p": len(F2P), "results": mutants}
    Path("/out/mutation.json").write_text(json.dumps(report, indent=1))
    if best:
        Path("/out/partial.patch").write_text(best[1])
    print(f"mutants={len(mutants)} killed={killed} score={report['score']} baseline={baseline}")


if __name__ == "__main__":
    main()
