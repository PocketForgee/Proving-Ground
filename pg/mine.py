"""Deterministic repo mining: a compact API map of the target repo (no LLM).

Lists, per module, public classes (with methods) and functions with their
signatures and the first line of their docstring. The map is what the
ideation prompt sees, so ideas are grounded in real extension points.
"""

import ast
from pathlib import Path

SKIP = {"_winconsole.py", "_compat.py", "_utils.py", "globals.py", "__init__.py"}


def _sig(fn: ast.FunctionDef) -> str:
    args = ast.unparse(fn.args)
    return f"{fn.name}({args})"


def _doc(node) -> str:
    doc = ast.get_docstring(node) or ""
    return doc.strip().splitlines()[0][:100] if doc.strip() else ""


def module_map(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            bases = ", ".join(ast.unparse(b) for b in node.bases)
            out.append(f"class {node.name}({bases})  # {_doc(node)}")
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and (
                    not item.name.startswith("_") or item.name == "__init__"
                ):
                    out.append(f"    def {_sig(item)}")
        elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            out.append(f"def {_sig(node)}  # {_doc(node)}")
    return out


def repo_map(repo: Path, package: str = "src/click") -> str:
    pkg = repo / package
    lines = []
    for path in sorted(pkg.glob("*.py")):
        if path.name in SKIP:
            continue
        lines.append(f"## {package}/{path.name} ({len(path.read_text(encoding='utf-8').splitlines())} lines)")
        lines += module_map(path)
        lines.append("")
    return "\n".join(lines)


def public_names(repo: Path, package: str = "src/click") -> list[str]:
    """Names exported from the package __init__ (what already exists)."""
    tree = ast.parse((repo / package / "__init__.py").read_text(encoding="utf-8"))
    names = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            names += [a.asname or a.name for a in node.names]
    return sorted(names)


if __name__ == "__main__":
    import sys

    text = repo_map(Path(sys.argv[1]))
    print(text)
    print(f"\n# {len(text.splitlines())} lines, ~{len(text) // 4} tokens", file=sys.stderr)
