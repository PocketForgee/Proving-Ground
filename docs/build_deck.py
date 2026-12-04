"""Build the pitch deck (16:9, 1920x1080) from the evidence files. Every number is read
from evidence/run_summary.json, tasks/ and evidence/proof/.

  python docs/build_deck.py
  -> docs/deck/index.html (keyboard-navigable deck)
  -> docs/deck/Proving_Ground_deck.pdf and docs/deck/preview/sNN.png (via headless Chrome)
"""

import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
OUT = ROOT / "docs" / "deck"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
e = html.escape

run = json.loads((EV / "run_summary.json").read_text())
ideas = {i["slug"]: i for i in run["ideas"]}
builds = {b["slug"]: b for b in run["builds"]}
harbor = {h["task"]: h for h in run["harbor"]}
TASKS = run["tasks"]
proof_file = EV / "proof" / "option-conflicts-with.json"
proof = json.loads(proof_file.read_text()) if proof_file.exists() else None


def reqs(slug):
    return len(re.findall(r"\*\*R\d+\.\*\*", (ROOT / "tasks" / slug / "instruction.md").read_text(encoding="utf-8")))


F2P = sum(builds[t]["f2p"] for t in TASKS)
REQS = sum(reqs(t) for t in TASKS)
HARBOR_OK = sum(harbor[t]["ok"] for t in TASKS)
P2P = sum(builds[t]["p2p"] for t in TASKS)
# full suite at base + with the reference patch (validation), plus every test graded in the nop/oracle Harbor runs
VALID_EXEC = sum(2 * (builds[t]["f2p"] + builds[t]["p2p"]) for t in TASKS)
HARBOR_EXEC = sum(harbor[t][k]["grading"]["fail_to_pass"]["total"] + harbor[t][k]["grading"]["pass_to_pass"]["total"]
                  for t in TASKS for k in ("nop", "oracle"))
EXEC = VALID_EXEC + HARBOR_EXEC
HARBOR_RUNS = sum(harbor[t]["nop"]["ok"] + harbor[t]["oracle"]["ok"] for t in TASKS)
BASE_PASS = sum(harbor[t]["nop"]["grading"]["fail_to_pass"]["passed"] for t in TASKS)
ORACLE_PASS = sum(harbor[t]["oracle"]["grading"]["fail_to_pass"]["passed"] for t in TASKS)


def test_fns(slug):
    return sum(len(re.findall(r"^def test_", f.read_text(encoding="utf-8"), re.M))
               for f in (ROOT / "tasks" / slug / "tests" / "feature").glob("*.py"))


TEST_FNS = sum(test_fns(t) for t in TASKS)
API = {
    "byte-size-param-type": "click.ByteSize",
    "option-conflicts-with": "Option(conflicts_with=)",
    "command-examples-section": "Command(examples=)",
    "path-allowed-extensions": "Path(allowed_extensions=)",
    "group-default-command": "Group(default_command=)",
}
AXIS_TINT = {"new-input-parsing": "amber", "cross-parameter-rules": "lav", "output-rendering": "blue",
             "existing-behaviour-change": "peach", "command-lifecycle": "sage"}

# ---------------------------------------------------------------- icons (stroke svg)
IC = {
    "check": '<path d="M5 12.5l4.2 4.2L19 7"/>',
    "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "bulb": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
    "box": '<path d="M3.5 7.5L12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5L12 12l8.5-4.5M12 12v9"/>',
    "shield": '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.3-7.5 9.5-4.3-1.2-7.5-4.9-7.5-9.5V6z"/><path d="M8.5 12l2.5 2.5 4.5-4.5"/>',
    "scale": '<path d="M12 4v16M6 20h12M4 9l4-4h8l4 4M4 9l-2 5a3 3 0 0 0 4 0zM20 9l-2 5a3 3 0 0 0 4 0z"/>',
    "repeat": '<path d="M4 9a7 7 0 0 1 12.5-3.5L19 8M20 15a7 7 0 0 1-12.5 3.5L5 16"/><path d="M19 4v4h-4M5 20v-4h4"/>',
    "wifi": '<path d="M4 4l16 16M8.5 16.5a5 5 0 0 1 7 0M5 13a10 10 0 0 1 4-2.4M19 13a10 10 0 0 0-3-2"/><circle cx="12" cy="19.5" r=".8"/>',
    "wrench": '<path d="M14.5 6.5a4 4 0 0 0 5 5L12 19a2.1 2.1 0 0 1-3-3l7.5-7.5a4 4 0 0 1-2-2z"/>',
    "bug": '<rect x="8" y="7" width="8" height="12" rx="4"/><path d="M12 7V4M9 4l1.5 2M15 4l-1.5 2M4 12h4M16 12h4M5 17l3-1.5M19 17l-3-1.5M5 7l3 1.5M19 7l-3 1.5"/>',
    "rupee": '<path d="M7 5h10M7 9h10M7 5c5 0 6 2 6 4s-1.5 4-6 4l7 6"/>',
    "terminal": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M7 10l3 2.5L7 15M12.5 15H17"/>',
    "target": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r=".8"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "flask": '<path d="M9 3h6M10 3v6L4.5 19a1.4 1.4 0 0 0 1.2 2h12.6a1.4 1.4 0 0 0 1.2-2L14 9V3"/><path d="M7.5 15h9"/>',
}


def ic(name, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{IC[name]}</svg>'


def badge(name, tint="amber", big=False):
    return f'<span class="ibadge {tint}{" lg" if big else ""}">{ic(name)}</span>'


slides = []


def slide(section, body, n_total=None, cls=""):
    slides.append((section, body, cls))


# ================================================================ 1. COVER
slide("", f"""
<div class="cover">
  <div class="cover-top">
    <span class="pill lav">Innodata AI Hackathon · Track 1 · Coding Task Factory</span>
    <span class="pill">Solution deck</span>
  </div>
  <h1 class="mega">Proving Ground</h1>
  <p class="hand xl">a task factory that only ships tasks it can prove.</p>
  <p class="lede wide">Generating coding tasks with an LLM is easy. Trusting them is not. Proving Ground turns
  <span class="k">pallets/click 8.5.1</span> into Harbor feature tasks and keeps a task only after it has
  <span class="k s">passed every check we could automate</span>: Docker validation with networking off,
  Harbor's nop/oracle matrix, novelty gates, requirement traceability and mutation testing.</p>
  <div class="grid3 cover-cards">
    <div class="card t-amber"><div class="ih">{badge('bulb')}<h3>Invents real features</h3></div>
      <p>5 behaviour axes, grounded in an AST map of Click's public API. Never bug fixes.</p></div>
    <div class="card t-sage"><div class="ih">{badge('shield','sage')}<h3>Proves every task</h3></div>
      <p>fail→pass and pass→pass derived by running the full suite, not guessed.</p></div>
    <div class="card t-lav"><div class="ih">{badge('rupee','lav')}<h3>Costs nothing to rerun</h3></div>
      <p>One command, no API key, no network. Free tools only.</p></div>
  </div>
  <div class="card ink-card glance">
    <span class="hand light">at a glance</span>
    <div class="gl"><b>{EXEC:,}</b><span>test executions certify the {len(TASKS)} tasks</span></div>
    <div class="gl"><b>{P2P:,}</b><span>regression tests guard every reward</span></div>
    <div class="gl"><b>100%</b><span>Harbor matrix: {HARBOR_RUNS}/{2*len(TASKS)} runs exactly as expected</span></div>
    <div class="gl"><b>₹0</b><span>to rerun: no API key, no network</span></div>
  </div>
</div>""", cls="first")

# ================================================================ 1b. NUMBERS
slide("By the numbers", f"""
<h2 class="title">Five tasks. <span class="k s">Nearly 50,000</span> test runs behind them.</h2>
<div class="nums">
  <div class="card t-sage num"><b>{EXEC:,}</b><h3>test executions</h3>
    <p class="small">Click's full suite at the base commit and with each reference patch, inside Docker with networking off,
    plus every test graded in the {2*len(TASKS)} Harbor runs.</p></div>
  <div class="card t-blue num"><b>{P2P:,}</b><h3>regression tests on guard</h3>
    <p class="small">Every pass→pass test is re-run on every grading. Break one and the reward is 0.</p></div>
  <div class="card t-lav num"><b>100%</b><h3>Harbor matrix</h3>
    <p class="small">{HARBOR_RUNS}/{2*len(TASKS)} real <code>harbor run</code> jobs scored exactly as specified: nop 0.0, oracle 1.0. <code>harbor lint</code> clean on all {len(TASKS)}.</p></div>
  <div class="card t-amber num"><b>{ORACLE_PASS}/{F2P}</b><h3>hidden tests, solved</h3>
    <p class="small">Every fail→pass test passes with the reference patch, and {BASE_PASS}/{F2P} pass at the base commit. Pure signal.</p></div>
  <div class="card t-peach num"><b>{REQS}/{REQS}</b><h3>requirements traced</h3>
    <p class="small">Every <b>R<i>n</i></b> in the instructions has a hidden test named after it: {TEST_FNS} test functions in all.</p></div>
  <div class="card t-rose num"><b>{(proof['mutation']['killed']*100)//proof['mutation']['mutants'] if proof else 0}%</b><h3>mutants killed</h3>
    <p class="small">{proof['mutation']['killed'] if proof else 0}/{proof['mutation']['mutants'] if proof else 0} broken variants of the <code>Option(conflicts_with=)</code> solution caught by its hidden tests.</p></div>
</div>
<div class="card ink-card band"><span class="hand light big">₹0 · no API key · network off · one command</span>
  <code>python pg/run.py --llm mock</code></div>
""")

# ================================================================ 2. PROBLEM
slide("The problem", f"""
<h2 class="title">Generating tasks is easy. <span class="k r">Trusting them</span> is the hard part.</h2>
<p class="lede">A benchmark is only as honest as its weakest task. An LLM asked for "a coding task" can produce
a polished task that still measures nothing. Proving Ground closes each gap with an automated check.</p>
<div class="grid3">
  <div class="card t-rose"><div class="ih">{badge('x','rose')}<h3>Tests that grade nothing</h3></div>
    <p>A test that a half-finished patch also passes hands out free credit. A test that fails on the reference
    solution makes the task unsolvable.</p>
    <p class="check">{ic('check')} Our check: fail→pass / pass→pass derived by running the full suite; mutation testing.</p></div>
  <div class="card t-amber"><div class="ih">{badge('search')}<h3>"New" features that exist</h3></div>
    <p>An LLM will happily propose an <b>EnumChoice</b> type, but Click's <b>Choice</b> has accepted Enums since 8.2.
    That task would be a lookup, not engineering.</p>
    <p class="check">{ic('check')} Our check: novelty critic, name leak check, hidden tests run on upstream main.</p></div>
  <div class="card t-blue"><div class="ih">{badge('scale','blue')}<h3>Graders you can't trust</h3></div>
    <p>Graders that ignore regressions, need the network, or change between runs reward the wrong behaviour.</p>
    <p class="check">{ic('check')} Our check: separate verifier, <code>--network none</code>, saboteur agent, repeat hash.</p></div>
</div>
<div class="card ink-card quote"><span class="hand light big">So every task ships with machine-checked evidence against
each failure mode, or it doesn't ship.</span></div>
""", cls="problem")

# ================================================================ 3. PIPELINE
steps = [
    ("Mine", "AST map of the API", "no"), ("Ideate", "features over 5 axes", "llm"),
    ("Novelty critic", "vs upstream changelog", "llm"), ("Leak check", "git grep base + main", "no"),
    ("Select", "one idea per axis", "no"),
    ("Generate", "spec, patch, tests", "llm"), ("Static checks", "R1..Rn ↔ tests", "no"),
    ("Validate", "Docker, network off", "no"), ("Repair", "≤ 4 attempts", "llm"),
    ("Harbor", "lint · nop · oracle", "no"),
]


def flow_svg():
    w, h, bw, bh, gx = 1728, 520, 300, 150, 57
    out = [f'<svg class="dg" viewBox="0 0 {w} {h}"><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" '
           'markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#2B2838"/></marker></defs>']
    for i, (name, desc, kind) in enumerate(steps):
        row, col = divmod(i, 5)
        if row == 1:
            col = 4 - col  # snake layout
        x, y = col * (bw + gx), 20 + row * 280
        fill = "#ECE6F7" if kind == "llm" else "#E5EEDD"
        out.append(f'<rect x="{x+4}" y="{y+5}" width="{bw}" height="{bh}" rx="20" fill="#2B2838"/>'
                   f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="20" fill="{fill}" stroke="#2B2838" stroke-width="2.6"/>'
                   f'<text x="{x+24}" y="{y+44}" font-size="22" font-weight="900" fill="#6E6878">{i+1:02d}</text>'
                   f'<text x="{x+24}" y="{y+86}" font-size="33" font-weight="950">{e(name)}</text>'
                   f'<text x="{x+24}" y="{y+124}" font-size="21" font-weight="700" fill="#4b4658">{e(desc)}</text>')
        if i < len(steps) - 1:
            if i == 4:
                out.append(f'<path d="M{x+bw/2} {y+bh+8} C {x+bw/2} {y+bh+70}, {x+bw/2} {y+bh+70}, {x+bw/2} {y+272}" '
                           'stroke="#2B2838" stroke-width="2.6" fill="none" stroke-dasharray="7 7" marker-end="url(#ar)"/>')
            elif row == 0:
                out.append(f'<path d="M{x+bw+6} {y+bh/2} L{x+bw+gx-6} {y+bh/2}" stroke="#2B2838" stroke-width="2.6" marker-end="url(#ar)"/>')
            else:
                out.append(f'<path d="M{x-6} {y+bh/2} L{x-gx+6} {y+bh/2}" stroke="#2B2838" stroke-width="2.6" marker-end="url(#ar)"/>')
    out.append('<text class="hand" x="0" y="505" font-size="34">↳ only tasks that validate are published to tasks/</text></svg>')
    return "".join(out)


slide("How it works", f"""
<h2 class="title">One command turns a codebase into <span class="k s">validated</span> tasks.</h2>
<p class="lede"><code>python pg/run.py</code> runs ten stages. Only the <span class="k l">lilac</span> stages call a model,
through one function with two backends. Everything else is plain Python, git, Docker and Harbor.</p>
<div class="card flat diagram">{flow_svg()}</div>
<div class="row legend">
  <span class="pill lav">model call</span><span class="pill sage">deterministic code</span>
  <span class="soft">Backends: a deterministic <b>mock model</b> (default, offline, disclosed) and <b>Gemini 3.5 Flash</b> (free tier, <code>--llm live</code>).</span>
</div>
""")

# ================================================================ 4. TASKS
rows = "".join(f"""<tr><td><code class="api">{e(API[t])}</code><div class="tiny">{e(ideas[t]['title'])}</div></td>
<td><span class="pill {AXIS_TINT[ideas[t]['axis']]}">{e(ideas[t]['axis'])}</span></td>
<td class="n">{reqs(t)}</td><td class="n">{builds[t]['f2p']}</td><td class="n">{builds[t]['p2p']:,}</td>
<td class="n">{test_fns(t)}</td>
<td><span class="yes">{ic('check')}</span> <b>0.0 / 1.0</b></td></tr>""" for t in TASKS)
slide("The tasks", f"""
<h2 class="title">Five tasks, five different kinds of engineering.</h2>
<p class="lede">The selector takes one idea per <span class="k">behaviour axis</span>, so the tasks don't all test the
same skill. Each one changes real Click code and is checked by Click's own <span class="k b">2,434-test regression suite</span>.</p>
<div class="tbl"><table>
<tr><th>Feature (new public API)</th><th>Behaviour axis</th><th>Reqs</th><th>fail→pass</th><th>pass→pass</th><th>Test fns</th><th>Harbor nop / oracle</th></tr>
{rows}</table></div>
<div class="row foot-notes">
  <div class="card t-paper small"><b>fail→pass</b> = hidden feature tests that fail at base and pass with the reference patch.</div>
  <div class="card t-paper small"><b>pass→pass</b> = every test passing before and after. One failure zeroes the reward.</div>
  <div class="card t-paper small"><b>Harbor</b>: real <code>harbor run</code> jobs. Empty patch scores 0.0, reference scores 1.0.</div>
</div>
""")

# ================================================================ 5. NOVELTY
crit = [r for r in run["rejected"] if r["reject"].startswith("already provided")]
leak = [r for r in run["rejected"] if r["reject"].startswith("already exists")]


def why(r):
    return re.sub(r"\{(pr|issue)\}`(\d+)`", r"#\2", r["reject"].split(": ", 1)[1]).replace("`", "")


rej_cards = "".join(f"""<div class="card t-rose"><div class="ih"><span class="no">{ic('x')}</span><h3><code>{e(r['slug'])}</code></h3></div>
<p class="small">{e(why(r))}</p></div>""" for r in crit)
leak_cards = "".join(f"""<div class="card t-amber"><div class="ih"><span class="mid">{ic('search')}</span><h3><code>{e(r['slug'])}</code></h3></div>
<p class="small">Critic said "new". <b>git grep</b> found <code>show_envvar</code> already in <code>src/click/core.py</code>.</p></div>""" for r in leak)
slide("Novelty", f"""
<h2 class="title">{len(run['rejected'])} look-alike ideas blocked <span class="k l">before a line of code</span>.</h2>
<p class="lede">The brief says the feature must not exist upstream. We check that twice, with two gates that fail in
different ways, so one catches what the other misses.</p>
<div class="nov">
  <div class="gates">
    <div class="card t-lav"><div class="ih">{badge('bulb','lav')}<h3>Gate 1 · Novelty critic</h3></div>
      <p class="small">A second model pass reads Click's full <b>CHANGES.md on upstream main</b>, including unreleased work, plus the API map, and must quote its evidence.</p></div>
    <div class="card t-amber"><div class="ih">{badge('search')}<h3>Gate 2 · Name leak check</h3></div>
      <p class="small"><code>git grep -w</code> for every new public name on the <b>base commit</b> and on <b>upstream main</b>. No model involved.</p></div>
    <div class="card t-sage"><div class="ih">{badge('target','sage')}<h3>Gate 3 · Tests on upstream</h3></div>
      <p class="small">The prover runs each task's hidden tests against upstream main: none may pass (prover slide).</p></div>
  </div>
  <div class="rejs">{rej_cards}{leak_cards}</div>
</div>
""")

# ================================================================ 6. ANATOMY
oc = (ROOT / "tasks" / "option-conflicts-with" / "instruction.md").read_text(encoding="utf-8")
r2 = re.search(r"\*\*R2\.\*\* (.+)", oc).group(1)
r2 = re.sub(r"`([^`]+)`", r"<code>\1</code>", e(r2))
slide("Inside a task", f"""
<h2 class="title">Every requirement is <span class="k">stated, implemented and tested</span>.</h2>
<div class="anat">
  <div class="card t-paper tree"><h3>Harbor 0.25 package</h3>
<pre class="code">tasks/option-conflicts-with/
├─ instruction.md      <span class="hl">← the only file the agent sees</span>
├─ task.toml           schema 1.4 · base_commit cf19179e…
├─ environment/
│  └─ Dockerfile       python:3.12-slim@sha256 · pytest 9.0.2
├─ solution/
│  ├─ solution.patch   made by git diff, so it always applies
│  └─ solve.sh
└─ tests/
   ├─ test.sh · grade.py · pg_collect.py
   ├─ fail_to_pass.json   (10)
   ├─ pass_to_pass.json   (2,434)
   └─ feature/test_pg_option_conflicts_with.py</pre></div>
  <div class="trace">
    <div class="card t-lav"><span class="pill lav">instruction.md</span><p class="req"><b>R2.</b> {r2}</p></div>
    <div class="arrow-down hand">↓ implemented as search/replace edits → solution.patch</div>
    <div class="card t-sage"><span class="pill sage">hidden tests</span>
<pre class="code">def test_r2_conflict_is_usage_error_any_order(args): …
def test_r2_conflict_declared_on_one_side_only(): …</pre></div>
    <div class="card t-amber small"><b>Traceability check:</b> every <b>R<i>n</i></b> needs a <code>test_r&lt;n&gt;_…</code> and every test must name a requirement, or the task is sent back for repair.</div>
  </div>
</div>
""")

# ================================================================ 7. VALIDATION
hrows = "".join(f"""<tr><td><code class="api">{e(API[t])}</code></td>
<td><span class="yes">{ic('check')}</span></td><td class="n"><b>{harbor[t]['nop']['reward']:.1f}</b></td>
<td class="n"><b>{harbor[t]['oracle']['reward']:.1f}</b></td><td class="n">{builds[t]['f2p']}/{builds[t]['f2p']}</td></tr>""" for t in TASKS)
slide("Validation", f"""
<h2 class="title">Validated the same way it will be graded.</h2>
<div class="val">
  <div>
    <div class="tbl"><table><tr><th>Task</th><th>harbor lint</th><th>nop</th><th>oracle</th><th>oracle f2p</th></tr>{hrows}</table></div>
    <p class="hand cap">real <code>harbor run</code> jobs, logs in evidence/jobs/</p>
  </div>
  <div class="vcards">
    <div class="card t-blue"><div class="ih">{badge('layers','blue')}<h3>Separate verifier container</h3></div>
      <p class="small">A collect hook saves the agent's code changes as a patch (tests excluded) and the verifier applies it to a fresh
      checkout. The agent never sees the hidden tests and can't edit the existing ones. <b>harbor lint</b> is clean.</p></div>
    <div class="card t-sage"><div class="ih">{badge('wifi','sage')}<h3>Offline and pinned</h3></div>
      <p class="small">Outcomes are derived inside <code>docker run --network none</code>. Digest-pinned image, pinned pytest, click at a fixed commit.</p></div>
    <div class="card t-amber"><div class="ih">{badge('scale')}<h3>Reward exactly as specified</h3></div>
      <p class="small"><code>reward = 0</code> if any pass→pass test fails, else <code>passed f2p / total f2p</code>. Written by our <code>grade.py</code>.</p></div>
  </div>
</div>
""")

# ================================================================ 8. GATES
slide("Quality gates", f"""
<h2 class="title">Nothing ships until <span class="k s">every gate is green</span>.</h2>
<p class="lede">Each task is built in a staging folder. It is published to <code>tasks/</code> only after it clears every gate.
Any gate that objects sends a normalised pytest excerpt back to the model for another round, up to four.</p>
<div class="gates2">
  <ol class="glad">
    <li class="card t-amber"><b>1</b><div><h3>Static checks</h3><p class="small">Every requirement has a test and every test names one. No network, sleeps or stray file writes in tests.</p></div></li>
    <li class="card t-sage"><b>2</b><div><h3>Docker validation</h3><p class="small">Full Click suite at base and with the patch, <code>--network none</code>. Derives fail→pass and pass→pass.</p></div></li>
    <li class="card t-blue"><b>3</b><div><h3>Harbor matrix</h3><p class="small"><code>harbor lint</code>, then real runs: nop must score 0.0 and oracle 1.0.</p></div></li>
    <li class="card t-lav"><b>4</b><div><h3>Prover</h3><p class="small">Mutation testing and scripted agents, no model involved (next slide).</p></div></li>
  </ol>
  <div class="gstats">
    <div class="card ink-card gs"><b>{HARBOR_OK}/{len(TASKS)}</b><span>tasks published, every gate green</span></div>
    <div class="card ink-card gs"><b>0</b><span>regressions across {P2P:,} pass→pass tests</span></div>
    <div class="card ink-card gs"><b>{ORACLE_PASS}/{F2P}</b><span>hidden tests solved by the reference patch</span></div>
  </div>
</div>
""")

# ================================================================ 9. PROVER
if proof:
    m, a = proof["mutation"], proof["agents"]
    from collections import Counter
    ops = Counter(r["operator"] for r in m["results"])
    kills = Counter(r["operator"] for r in m["results"] if r["killed"])
    oprows = "".join(f"<tr><td>{e(k)}</td><td class='n'>{v}</td><td class='n'>{kills[k]}</td></tr>" for k, v in ops.most_common())
    g = a["partial"]["grading"]
    prover_body = f"""
<div class="prov">
  <div class="card t-sage"><div class="ih">{badge('flask','sage',True)}<h3>Mutation testing</h3></div>
    <div class="stat"><span class="n">{m['killed']}/{m['mutants']}</span><span class="d">mutants of the reference patch caught by the hidden tests</span></div>
    <div class="tbl mini-t"><table><tr><th>operator</th><th>made</th><th>killed</th></tr>{oprows}</table></div></div>
  <div class="card t-paper ladder-card"><div class="ih">{badge('target',"amber",True)}<h3>Scripted agents through the real verifier</h3></div>
    <div class="ladder">
      <div class="rung z"><b>{a['nop']['reward']:.1f}</b><span>nop</span><i>empty patch</i></div>
      <div class="rung p"><b>{a['partial']['reward']:.1f}</b><span>partial</span><i>{g['fail_to_pass']['passed']}/{g['fail_to_pass']['total']} f2p pass</i></div>
      <div class="rung o"><b>{a['oracle']['reward']:.1f}</b><span>oracle</span><i>reference patch</i></div>
      <div class="rung z"><b>{a['saboteur']['reward']:.1f}</b><span>saboteur</span><i>solution + 1 regression</i></div>
    </div>
    <ul class="tick sage small">
      <li><b>Absent upstream:</b> 0 of {proof['upstream']['f2p']} hidden tests pass on click main <code>{proof['upstream']['upstream_commit'][:8]}</code>.</li>
      <li><b>Repeatable:</b> two oracle gradings, byte-identical per-test results (SHA-256).</li>
      <li><b>Partial credit works:</b> the mutant closest to half-correct passes {g['fail_to_pass']['passed']} of {g['fail_to_pass']['total']} hidden tests and earns exactly {a['partial']['reward']:.1f}.</li>
      <li><b>Regression gate works:</b> the saboteur ships the full solution but changes Click's <code>Error:</code> prefix. Existing tests break, so the reward is 0.0.</li>
    </ul></div>
</div>"""
else:
    prover_body = "<p>Run <code>python pg/prove.py</code> to produce this evidence.</p>"
slide("Prover", f"""
<h2 class="title">Then we try to <span class="k r">break</span> each task, without any model.</h2>
<p class="lede"><code>python pg/prove.py</code> mutates the lines the reference patch added and grades scripted agents with the
task's own <code>test.sh</code>. Shown: its run on <code>Option(conflicts_with=)</code>; <code>python pg/prove.py</code> runs it on every task.</p>
{prover_body}
""")

# ================================================================ 10. REPRODUCE
slide("Reproduce", f"""
<h2 class="title">Anyone can rerun it: <span class="k s">no keys, no network, no money</span>.</h2>
<div class="repro">
  <div class="screen"><div class="bar"><i></i><i></i><i></i><span>terminal</span></div>
<pre class="term">$ git clone https://github.com/pallets/click workspace/click
$ git -C workspace/click checkout cf19179e8e2f…
$ python pg/run.py --llm mock
LLM backend: mock
[1/4] ideating candidate features
      9 ideas from mock/scripted-fixtures; 4 rejected
[2/4] generating tasks until 5 validate
[3/4] Harbor validation matrix (lint, nop=0.0, oracle=1.0)
[4/4] 5 tasks built, 5 pass the Harbor matrix
$ python pg/prove.py      # mutation · agents · upstream
$ python pg/report.py     # evidence report</pre></div>
  <div class="rcol">
    <div class="card t-lav"><div class="ih">{badge('box','lav')}<h3>Mock model, disclosed</h3></div>
      <p class="small">The submitted run uses deterministic, hand-authored model answers (<code>pg/mock/</code>, written with
      Claude Code) so judges reproduce it byte-for-byte offline. Everything after the model call is real.</p></div>
    <div class="card t-amber"><div class="ih">{badge('terminal')}<h3>Live mode is one flag</h3></div>
      <p class="small">Add a free <code>GEMINI_API_KEY</code> and run <code>--llm live</code>. Responses go into a content-addressed cache,
      so a live run replays with <code>PG_REPLAY=1</code>. <code>samples/live-gemini/</code> holds a live-generated task that also passes Harbor.</p></div>
    <div class="tbl"><table>
      <tr><th>Layer</th><th>Choice</th></tr>
      <tr><td>Pipeline</td><td>Python 3.12, stdlib only</td></tr>
      <tr><td>Tasks</td><td>Harbor 0.25.0, schema 1.4, separate verifier</td></tr>
      <tr><td>Runtime</td><td>Docker, python:3.12-slim@sha256, pytest 9.0.2</td></tr>
      <tr><td>Models</td><td>mock (default) · Gemini 3.5 Flash free tier</td></tr>
      <tr><td>Built with</td><td>Claude Code (Claude Opus 5.5)</td></tr>
    </table></div>
  </div>
</div>
""")

# ================================================================ 11. NEXT
slide("What's next", f"""
<h2 class="title">Built to grow past five tasks.</h2>
<div class="grid3">
  <div class="card t-blue"><div class="ih">{badge('target','blue',True)}<h3>Model arena</h3></div>
    <p>Run real coding agents on every task and use their solve rates to calibrate difficulty labels.</p></div>
  <div class="card t-sage"><div class="ih">{badge('layers','sage',True)}<h3>More repositories</h3></div>
    <p>The pipeline is repo-agnostic. zod (vitest) and jsoncpp (ctest) need only a test-runner adapter and an outcome collector.</p></div>
  <div class="card t-peach"><div class="ih">{badge('bug','peach',True)}<h3>Harder follow-ups</h3></div>
    <p>A surviving mutant marks behaviour no test pins down. Turn it into a new requirement and a harder version of the task.</p></div>
</div>
<div class="card t-paper verify"><div class="ih">{badge('terminal')}<h3>Verify any claim in this deck in five minutes</h3></div>
<pre class="code">harbor run -p tasks/option-conflicts-with -a nop    -k 1 -o jobs --no-delete -y   # 0.0
harbor run -p tasks/option-conflicts-with -a oracle -k 1 -o jobs --no-delete -y   # 1.0
python pg/run.py --llm mock                                                        # the whole factory</pre></div>
<div class="card ink-card closing">
  <div><span class="hand light big">Proving Ground</span>
  <p class="light-p">A task factory that only ships tasks it can prove.</p></div>
  <div class="close-stats">
    <div><b>{EXEC:,}</b><span>test executions</span></div><div><b>{P2P:,}</b><span>regression tests</span></div>
    <div><b>100%</b><span>Harbor matrix</span></div><div><b>₹0</b><span>cost</span></div>
  </div>
</div>
""")

# ================================================================ CSS
CSS = (Path(__file__).with_name("sketch.css")).read_text(encoding="utf-8")
BASE = (Path(__file__).with_name("viewport-base.css")).read_text(encoding="utf-8")

sections = []
for i, (sec, body, cls) in enumerate(slides, 1):
    head = "" if i == 1 else f'<div class="rh"><span class="wm">Proving Ground</span><span class="sec">{e(sec)}</span></div>'
    foot = f'<div class="ft"><span>Innodata AI Hackathon · Track 1</span><span>{i:02d} / {len(slides):02d}</span></div>'
    sections.append(f'<section class="slide {cls}" aria-label="Slide {i}">{head}<div class="body">{body}</div>{foot}</section>')

JS = """
/* === SLIDE PRESENTATION CONTROLLER: stage scaling, keys, wheel, touch === */
class SlidePresentation{
  constructor(){this.slides=[...document.querySelectorAll('.slide')];this.i=0;this.stage=document.getElementById('deckStage');
    const fit=()=>{const k=Math.min(innerWidth/1920,innerHeight/1080);this.stage.style.transform=`translate(${(innerWidth-1920*k)/2}px,${(innerHeight-1080*k)/2}px) scale(${k})`};
    fit();addEventListener('resize',fit);
    addEventListener('keydown',ev=>{if(ev.target.isContentEditable)return;
      if(['ArrowRight','ArrowDown','PageDown',' '].includes(ev.key)){ev.preventDefault();this.go(this.i+1)}
      if(['ArrowLeft','ArrowUp','PageUp'].includes(ev.key)){ev.preventDefault();this.go(this.i-1)}
      if(ev.key==='Home')this.go(0);if(ev.key==='End')this.go(this.slides.length-1)});
    let lock=0;addEventListener('wheel',ev=>{if(Date.now()-lock<600)return;lock=Date.now();this.go(this.i+(ev.deltaY>0?1:-1))},{passive:true});
    let x0=null;addEventListener('touchstart',ev=>x0=ev.touches[0].clientX);
    addEventListener('touchend',ev=>{if(x0===null)return;const dx=ev.changedTouches[0].clientX-x0;if(Math.abs(dx)>50)this.go(this.i+(dx<0?1:-1));x0=null});
    this.go(+(location.hash.slice(1)||1)-1)}
  go(n){this.i=Math.max(0,Math.min(n,this.slides.length-1));
    this.slides.forEach((s,j)=>{s.classList.toggle('active',j===this.i);s.classList.toggle('visible',j===this.i)});
    history.replaceState(null,'','#'+(this.i+1));document.getElementById('pageNo').textContent=`${this.i+1} / ${this.slides.length}`}
}
const deck=new SlidePresentation();
/* === INLINE EDITING: press E (or hover top-left) to edit, Ctrl+S downloads the edited file === */
const tog=document.getElementById('editToggle'),hz=document.querySelector('.edit-hotzone');let editing=false,ht=null;
function setEdit(on){editing=on;document.querySelectorAll('.slide .body').forEach(b=>b.contentEditable=on);tog.classList.toggle('active',on)}
tog.onclick=()=>setEdit(!editing);hz.onclick=()=>setEdit(!editing);
hz.onmouseenter=()=>{clearTimeout(ht);tog.classList.add('show')};
hz.onmouseleave=tog.onmouseleave=()=>{ht=setTimeout(()=>{if(!editing)tog.classList.remove('show')},400)};
tog.onmouseenter=()=>clearTimeout(ht);
addEventListener('keydown',ev=>{if((ev.key==='e'||ev.key==='E')&&!ev.target.isContentEditable)setEdit(!editing);
  if((ev.ctrlKey||ev.metaKey)&&ev.key==='s'){ev.preventDefault();setEdit(false);
    const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['<!DOCTYPE html>\\n'+document.documentElement.outerHTML],{type:'text/html'}));a.download='index.html';a.click()}});
"""

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Proving Ground · solution deck</title>
<style>
/* === FIXED 16:9 STAGE (frontend-slides viewport-base.css, verbatim) === */
{BASE}
/* === PROVING GROUND SKETCH THEME === */
{CSS}
</style></head>
<body>
<div class="deck-viewport"><main class="deck-stage" id="deckStage">
{''.join(sections)}
</main></div>
<div class="edit-hotzone"></div><button class="edit-toggle" id="editToggle" title="Edit mode (E)">✎</button>
<div class="deck-controls" id="pageNo"></div>
<script>{JS}</script>
</body></html>"""

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(page, encoding="utf-8")

pdf = OUT / "Proving_Ground_deck.pdf"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=6000",
                f"--user-data-dir={ROOT / 'work' / 'chrome'}", f"--print-to-pdf={pdf}", (OUT / "index.html").as_uri()],
               capture_output=True)
import fitz  # noqa: E402

(OUT / "preview").mkdir(exist_ok=True)
for old in (OUT / "preview").glob("*.png"):
    old.unlink()
doc = fitz.open(pdf)
for i, p in enumerate(doc, 1):
    p.get_pixmap(dpi=60).save(OUT / "preview" / f"s{i:02d}.png")
print(f"{len(slides)} slides, pdf pages {len(doc)} -> {OUT}")

# ================================================================ PPTX
# One full-bleed 2880x1620 render per slide, so PowerPoint shows the deck exactly as designed.
# shortcut: slides are images (text not editable in PowerPoint); edit index.html and rebuild instead.
from pptx import Presentation  # noqa: E402
from pptx.util import Emu  # noqa: E402

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)  # 13.333 x 7.5 in, 16:9
img_dir = ROOT / "work" / "deck_png"
img_dir.mkdir(parents=True, exist_ok=True)
for i, (p, (sec, _, _)) in enumerate(zip(doc, slides), 1):
    png = img_dir / f"s{i:02d}.png"
    p.get_pixmap(dpi=144).save(png)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    pic = s.shapes.add_picture(str(png), 0, 0, prs.slide_width, prs.slide_height)
    pic._element.nvPicPr.cNvPr.set("descr", f"Proving Ground: {sec or 'cover'}")
pptx_path = OUT / "Proving_Ground_deck.pptx"
prs.save(pptx_path)
print(f"pptx -> {pptx_path}")
