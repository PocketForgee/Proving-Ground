"""Ideation + diversity selection.

The LLM proposes candidate features grounded in the mined API map. Selection is
deterministic: one feature per behaviour axis, preferring distinct primary
modules, and rejecting ideas whose new public names already exist at base or
upstream (git grep on origin/main).
"""

import json
import re
import subprocess
from pathlib import Path

from env import WORK
from llm import complete_json
from mine import public_names, repo_map

AXES = {
    "new-input-parsing": "a new way to parse/convert user input (e.g. a new ParamType)",
    "cross-parameter-rules": "rules about how several parameters interact (constraints, dependencies, groups)",
    "output-rendering": "how something is displayed (help text, formatting, echo/terminal output)",
    "existing-behaviour-change": "a new option/keyword on an EXISTING API that changes its behaviour",
    "command-lifecycle": "how commands/groups/contexts are invoked, resolved, chained or completed",
}

SYSTEM = (
    "You are a senior maintainer of the Python library Click. You design realistic, "
    "self-contained feature requests that a contributor could implement in a few hours. "
    "Answer with JSON only."
)

PROMPT = """Below is the public API map of Click {version} (pallets/click).

{repo_map}

Already exported from `click`: {exports}

Propose {n} NEW feature ideas for Click. Rules:
- Each must be a NEW feature or a change to existing behaviour. Never a bug fix.
- It must not already exist in Click (check the API map and exports).
- Testable offline with pytest and click.testing.CliRunner: no network, no real terminal, no files outside a temp dir, no timing.
- Implementable by editing at most 3 files under src/click/, under ~150 changed lines.
- Spread ideas over these behaviour axes (at least two ideas per axis):
{axes}
- Ideas must differ in behaviour, not just names.

Return JSON: {{"ideas": [{{
  "slug": "kebab-case-id",
  "title": "short title",
  "axis": "one of the axis keys",
  "summary": "2-3 sentences: what the user can do afterwards and the exact rules",
  "primary_module": "src/click/<file>.py",
  "files": ["src/click/<file>.py", ...],
  "new_names": ["new public identifiers or keyword arguments introduced"],
  "why_realistic": "one sentence"
}}]}}"""


CRITIC_SYSTEM = (
    "You are a strict Click maintainer reviewing proposed features for novelty. "
    "Answer with JSON only."
)

CRITIC = """Below is Click's full changelog (upstream main, includes unreleased work), then
proposed features. For each proposal decide whether Click ALREADY provides this
behaviour (same capability, even under another name or as an option of an existing API)
either per the changelog or per the API map.

=== CHANGELOG ===
{changelog}
=== API MAP ===
{repo_map}
=== PROPOSALS ===
{proposals}

Return JSON: {{"verdicts": [{{"slug": "...", "exists": true|false, "evidence": "changelog line or API that provides it, or empty"}}]}}"""


def _git(repo: Path, *args) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8"
    ).stdout


def novelty_critic(repo: Path, ideas: list[dict]) -> dict[str, str]:
    """LLM check against CHANGES.md on upstream main. Returns {slug: evidence} of duplicates."""
    proposals = "\n".join(f"- {i['slug']}: {i['title']}. {i['summary']}" for i in ideas)
    data, _ = complete_json(CRITIC.format(
        changelog=_git(repo, "show", "origin/main:CHANGES.md"),
        repo_map=repo_map(repo), proposals=proposals,
    ), CRITIC_SYSTEM)
    return {v["slug"]: v.get("evidence", "") for v in data["verdicts"] if v.get("exists")}


def leaked_names(repo: Path, names: list[str]) -> list[str]:
    """New names that already appear in the base source or on upstream main."""
    hits = []
    for name in names:
        word = re.sub(r"[^A-Za-z0-9_]", "", name.split("=")[0].split("(")[0])
        if len(word) < 4:
            continue
        for ref in ("HEAD", "origin/main"):
            if _git(repo, "grep", "-w", "-l", word, ref, "--", "src"):
                hits.append(f"{word}@{ref}")
                break
    return hits


def propose(repo: Path, n: int = 12, version: str = "8.5.1") -> tuple[list[dict], str]:
    prompt = PROMPT.format(
        version=version,
        repo_map=repo_map(repo),
        exports=", ".join(public_names(repo)),
        n=n,
        axes="\n".join(f"  - {k}: {v}" for k, v in AXES.items()),
    )
    data, model = complete_json(prompt, SYSTEM)
    return data["ideas"], model


def select(repo: Path, ideas: list[dict], count: int = 5) -> tuple[list[dict], list[dict]]:
    """Pick `count` ideas: distinct axes first, then distinct primary modules."""
    rejected, ok = [], []
    duplicates = novelty_critic(repo, ideas)
    for idea in ideas:
        if idea["slug"] in duplicates:
            rejected.append({**idea, "reject": f"already provided: {duplicates[idea['slug']]}"})
            continue
        if idea.get("axis") not in AXES:
            rejected.append({**idea, "reject": "unknown axis"})
            continue
        leaks = leaked_names(repo, idea.get("new_names", []))
        if leaks:
            rejected.append({**idea, "reject": f"already exists: {leaks}"})
            continue
        ok.append(idea)

    chosen, used_axes, used_modules = [], set(), set()
    for strict in (True, False):
        for idea in ok:
            if len(chosen) == count or idea in chosen:
                continue
            if idea["axis"] in used_axes:
                continue
            if strict and idea["primary_module"] in used_modules:
                continue
            chosen.append(idea)
            used_axes.add(idea["axis"])
            used_modules.add(idea["primary_module"])
    for idea in ok:  # fewer axes than count: fill with remaining ideas
        if len(chosen) < count and idea not in chosen:
            chosen.append(idea)
    return chosen, rejected


if __name__ == "__main__":
    import sys

    repo = Path(sys.argv[1])
    ideas, model = propose(repo)
    chosen, rejected = select(repo, ideas)
    out = {"model": model, "ideas": ideas, "chosen": [i["slug"] for i in chosen], "rejected": rejected}
    WORK.mkdir(exist_ok=True)
    (WORK / "ideas.json").write_text(json.dumps(out, indent=2))
    for i in chosen:
        print(f"[{i['axis']}] {i['slug']}: {i['title']}  ({i['primary_module']})")
    for r in rejected:
        print(f"REJECTED {r['slug']}: {r['reject']}")
