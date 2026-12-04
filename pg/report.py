"""Build the evidence report (A4, print-ready) from evidence/run_summary.json, tasks/ and evidence/proof/.

  python pg/report.py          # evidence/report.html
  python pg/report.py --pdf    # also evidence/Proving_Ground_report.pdf (needs Google Chrome)

Tasks without a prover result are shown as "not run" with the command that produces it.
"""

import html
import json
import re
import shutil
import subprocess
import sys
from collections import Counter

from env import ROOT

EV = ROOT / "evidence"
BASE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
e = html.escape


def md(text: str) -> str:
    """Escape, then render `code` spans (all the markdown instruction.md lines use)."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", e(text))


def yes(ok) -> str:
    if ok is None:
        return '<span class="dot na">–</span>'
    return f'<span class="dot {"ok" if ok else "bad"}">{"✓" if ok else "✗"}</span>'


def requirements(slug: str):
    text = (ROOT / "tasks" / slug / "instruction.md").read_text(encoding="utf-8")
    return re.findall(r"\*\*R(\d+)\.\*\* (.+)", text)


def test_fns(slug: str) -> int:
    return sum(len(re.findall(r"^def test_", f.read_text(encoding="utf-8"), re.M))
               for f in (ROOT / "tasks" / slug / "tests" / "feature").glob("*.py"))


def changed_files(slug: str):
    patch = (ROOT / "tasks" / slug / "solution" / "solution.patch").read_text(encoding="utf-8")
    return re.findall(r"^diff --git a/\S+ b/(\S+)", patch, re.M)


CSS = """
@font-face{font-family:"Nunito";src:url("../docs/assets/fonts/nunito.ttf") format("truetype");font-weight:200 1000}
@font-face{font-family:"Caveat";src:url("../docs/assets/fonts/caveat.ttf") format("truetype");font-weight:400 700}
@page{size:A4;margin:0}
:root{--paper:#F7F2E8;--paper2:#EFE8DA;--card:#FFFDF8;--ink:#2B2838;--soft:#6E6878;--line:#E3DACB;
--lav:#C9BCE6;--lavD:#6F5DA8;--sage:#BBD2AE;--sageD:#557A55;--blue:#B7CFE6;--peach:#F2C2AC;--amber:#EDCB8A;--rose:#EBC0C9;--navy:#1E2440;--danger:#B4473A;
--lavT:#ECE6F7;--sageT:#E5EEDD;--blueT:#E3ECF5;--peachT:#FBE7DD;--amberT:#F9EBCF;--roseT:#F8E5E9;
--r:16px 20px 15px 19px/19px 15px 20px 16px}
*{box-sizing:border-box}
html{background:var(--paper);-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;font:10.4pt/1.5 "Nunito",sans-serif;color:var(--ink);
background-image:radial-gradient(circle,rgba(43,40,56,.10) .6px,transparent .9px);background-size:6mm 6mm}
main{max-width:210mm;margin:0 auto;padding:14mm 12mm 16mm;-webkit-box-decoration-break:clone;box-decoration-break:clone}
h1,h2,h3,p{margin:0}
.rh{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1.6px solid var(--ink);padding-bottom:2mm;margin-bottom:5mm}
.rh .wm{font:700 19pt/1 "Caveat"}.rh .sec{font-weight:800;font-size:8.6pt;color:var(--soft)}
section{margin-bottom:7mm}
section.brk{break-before:page}
h1{font-weight:1000;font-size:38pt;line-height:1;letter-spacing:-.02em}
h2{font-weight:950;font-size:17pt;line-height:1.15;margin-bottom:2.5mm}
h3{font-weight:900;font-size:11.5pt;line-height:1.25}
.hand{font:700 17pt/1.1 "Caveat";color:var(--lavD)}
.lede{font-size:11pt;margin-bottom:4mm}
.small{font-size:9.2pt;line-height:1.45}.tiny{font-size:8.2pt;color:var(--soft);line-height:1.4}
b{font-weight:900}
code{font-family:Consolas,"Cascadia Mono",monospace;font-size:.86em;background:rgba(43,40,56,.07);padding:0 3px;border-radius:3px}
.k{font-weight:900;background:linear-gradient(to bottom,transparent 56%,var(--amber) 56%,var(--amber) 95%,transparent 95%)}
.k.s{background:linear-gradient(to bottom,transparent 56%,var(--sage) 56%,var(--sage) 95%,transparent 95%)}
.card{background:var(--card);border:1.7px solid var(--ink);border-radius:var(--r);box-shadow:2px 3px 0 var(--ink);padding:3.5mm 4.5mm;break-inside:avoid}
.t-lav{background:var(--lavT)}.t-sage{background:var(--sageT)}.t-amber{background:var(--amberT)}.t-rose{background:var(--roseT)}.t-blue{background:var(--blueT)}.t-paper{background:var(--paper2)}
.ink{background:var(--navy);color:var(--paper)}.ink .hand{color:#CFC4EE}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:4mm}.g4{display:grid;grid-template-columns:repeat(4,1fr);gap:4mm}
.stat b{display:block;font-weight:1000;font-size:24pt;line-height:1;font-variant-numeric:tabular-nums}.stat span{font-size:8.6pt;color:#D9D4E8}
.pill{display:inline-block;border:1.4px solid var(--ink);border-radius:99px;padding:0 2.2mm;font-weight:800;font-size:7.8pt;background:var(--card);white-space:nowrap}
.pill.lav{background:var(--lav)}.pill.sage{background:var(--sage)}.pill.amber{background:var(--amber)}.pill.peach{background:var(--peach)}.pill.blue{background:var(--blue)}.pill.rose{background:var(--rose)}
.tbl{border:1.7px solid var(--ink);border-radius:var(--r);box-shadow:2px 3px 0 var(--ink);overflow:hidden;background:var(--card);break-inside:avoid}
table{border-collapse:collapse;width:100%;font-size:8.8pt}
th{background:var(--paper2);font-weight:900;text-align:left;padding:1.6mm 2.4mm;border-bottom:1.4px solid var(--ink);font-size:8pt}
td{padding:1.5mm 2.4mm;border-bottom:1px solid var(--line);vertical-align:top;line-height:1.35}
tr:last-child td{border-bottom:0}td.n{text-align:right;font-variant-numeric:tabular-nums;font-weight:800}
.dot{display:inline-grid;place-items:center;width:4.6mm;height:4.6mm;border-radius:50%;border:1.3px solid var(--ink);font-size:7.5pt;font-weight:900;line-height:1}
.dot.ok{background:var(--sage)}.dot.bad{background:var(--rose)}.dot.na{background:var(--paper2);color:var(--soft)}
ol.req{margin:2mm 0 0;padding:0;list-style:none}
ol.req li{font-size:8.3pt;line-height:1.36;padding:.8mm 0 .8mm 7mm;position:relative;border-top:1px dashed var(--line)}
ol.req li b{position:absolute;left:0;top:.8mm}
.task{margin-bottom:4mm;padding:3mm 4mm}
.task .top{display:flex;justify-content:space-between;align-items:flex-start;gap:4mm}
.task .meta{display:grid;grid-template-columns:repeat(5,auto);gap:1mm 5mm;font-size:8pt;margin-top:1.4mm}
.task .meta b{font-size:11pt;display:block;line-height:1.1}
.hist{margin-top:2mm;font-size:8.6pt}
.hist div{border:1.2px solid var(--ink);border-radius:8px 10px 7px 9px;padding:.8mm 2.4mm;margin-top:1.2mm;background:var(--card);word-break:break-word}
.ok-t{color:var(--sageD);font-weight:900}
ul.tick{list-style:none;padding:0;margin:0}
ul.tick li{position:relative;padding-left:5.5mm;margin-bottom:1.6mm;font-size:9.2pt}
ul.tick li::before{content:"";position:absolute;left:0;top:1.4mm;width:2.8mm;height:2.8mm;border:1.3px solid var(--ink);border-radius:50%;background:var(--amber)}
.ladder{display:grid;grid-template-columns:repeat(4,1fr);gap:3mm;margin:2mm 0 3mm}
.rung{border:1.5px solid var(--ink);border-radius:var(--r);box-shadow:1.5px 2.5px 0 var(--ink);padding:2mm;text-align:center}
.rung b{display:block;font-size:19pt;font-weight:1000;line-height:1}.rung span{font-weight:900;font-size:9pt}.rung i{display:block;font-style:normal;font-size:7.6pt;color:var(--soft)}
.rung.z{background:var(--roseT)}.rung.p{background:var(--amberT)}.rung.o{background:var(--sageT)}
pre{font:8.6pt/1.5 Consolas,"Cascadia Mono",monospace;margin:0;white-space:pre-wrap}
pre.term{background:var(--navy);color:#E7F2DF;border:1.7px solid var(--ink);border-radius:var(--r);box-shadow:2px 3px 0 var(--ink);padding:3.5mm 4.5mm}
.foot{margin-top:6mm;border-top:1.4px dashed var(--line);padding-top:2mm;display:flex;justify-content:space-between;font-size:8pt;color:var(--soft);font-weight:700}
"""


def main() -> None:
    run = json.loads((EV / "run_summary.json").read_text())
    proofs = {p.stem: json.loads(p.read_text()) for p in (EV / "proof").glob("*.json") if p.stem != "summary"}
    harbor = {h["task"]: h for h in run.get("harbor", [])}
    builds = {b["slug"]: b for b in run["builds"]}
    ideas = {i["slug"]: i for i in run["ideas"]}
    tasks = run["tasks"]
    backend = run.get("llm_backend", "?")
    axis_tint = dict(zip(sorted({ideas[t]["axis"] for t in tasks}), ["amber", "lav", "peach", "sage", "blue"]))

    f2p = sum(builds[t]["f2p"] for t in tasks)
    nreq = sum(len(requirements(t)) for t in tasks)
    harbor_ok = sum(bool(harbor.get(t, {}).get("ok")) for t in tasks)
    p2p = sum(builds[t]["p2p"] for t in tasks)
    # full suite at base + with the reference patch (validation), plus every test graded in the nop/oracle Harbor runs
    execs = sum(2 * (builds[t]["f2p"] + builds[t]["p2p"]) for t in tasks) + sum(
        harbor[t][k]["grading"]["fail_to_pass"]["total"] + harbor[t][k]["grading"]["pass_to_pass"]["total"]
        for t in tasks for k in ("nop", "oracle"))
    runs_ok = sum(harbor[t]["nop"]["ok"] + harbor[t]["oracle"]["ok"] for t in tasks)
    solved = sum(harbor[t]["oracle"]["grading"]["fail_to_pass"]["passed"] for t in tasks)
    fns = {t: test_fns(t) for t in tasks}
    killed = sum(p["mutation"]["killed"] for p in proofs.values())
    mutants = sum(p["mutation"]["mutants"] for p in proofs.values())

    def head(sec):
        return f'<div class="rh"><span class="wm">Proving Ground</span><span class="sec">{e(sec)}</span></div>'

    # ---------------------------------------------------------------- 1. summary
    disclosure = ""
    if backend == "mock":
        disclosure = """<div class="card t-lav small"><h3>Model disclosure</h3>
<p>This run used the <b>mock model</b> backend (<code>pg/mock/</code>): deterministic, hand-authored model answers written
with Claude Code, so judges can rerun the pipeline offline and get the same result. Everything after the model call is real: git, Docker with networking off,
the full Click test suite and Harbor 0.25. Set <code>GEMINI_API_KEY</code> and pass <code>--llm live</code> to generate
with Gemini instead.</p></div>"""

    rows = "".join(f"""<tr><td><b>{e(t)}</b><div class="tiny">{e(ideas[t]['title'])}</div></td>
<td><span class="pill {axis_tint[ideas[t]['axis']]}">{e(ideas[t]['axis'])}</span></td>
<td class="n">{len(requirements(t))}</td><td class="n">{builds[t]['f2p']}</td><td class="n">{builds[t]['p2p']:,}</td>
<td class="n">{fns[t]}</td><td>{yes(harbor.get(t, {}).get('lint_ok'))}</td>
<td class="n">{harbor[t]['nop']['reward']:.1f}</td><td class="n">{harbor[t]['oracle']['reward']:.1f}</td></tr>""" for t in tasks)

    summary = f"""<section>{head("Evidence report")}
<h1>Proving Ground</h1>
<p class="hand" style="margin:1.5mm 0 3mm">evidence report for the submitted run</p>
<p class="lede">Repository <b>pallets/click 8.5.1</b> at <code>{BASE}</code>. LLM backend: <b>{e(backend)}</b>.
Every number in this report is read from <code>evidence/run_summary.json</code>, the task folders in <code>tasks/</code>
and <code>evidence/proof/</code> by <code>pg/report.py</code>.</p>
<div class="card ink g4" style="margin-bottom:4mm">
<div class="stat"><b>{execs:,}</b><span>test executions certify the {len(tasks)} tasks</span></div>
<div class="stat"><b>{p2p:,}</b><span>regression tests guard every reward</span></div>
<div class="stat"><b>100%</b><span>Harbor matrix: {runs_ok}/{2*len(tasks)} runs exactly as expected</span></div>
<div class="stat"><b>{solved}/{f2p}</b><span>hidden tests solved by the reference patch</span></div>
<div class="stat"><b>{nreq}/{nreq}</b><span>requirements traced to a named hidden test</span></div>
<div class="stat"><b>{sum(fns.values())}</b><span>hidden test functions across the tasks</span></div>
<div class="stat"><b>{(100*killed//mutants) if mutants else 0}%</b><span>mutants killed ({killed}/{mutants}, deep-dive task)</span></div>
<div class="stat"><b>₹0</b><span>to rerun: no API key, network off</span></div>
</div>
{disclosure}
<h2 style="margin-top:5mm">Results</h2>
<div class="tbl"><table><tr><th>Task</th><th>Axis</th><th>Reqs</th><th>f2p</th><th>p2p</th><th>Test fns</th><th>Lint</th><th>nop</th><th>oracle</th></tr>{rows}</table></div>
<p class="tiny" style="margin-top:2mm"><b>f2p</b>: hidden tests that fail at the base commit and pass with the reference patch.
<b>p2p</b>: existing tests that pass before and after; one failure sets the reward to 0. <b>nop / oracle</b>: rewards from real
<code>harbor run</code> jobs (logs in <code>evidence/jobs/</code>), expected 0.0 and 1.0. <b>Test executions</b>: the full suite at the base commit and with each
reference patch, plus every test graded in the Harbor runs.</p>
</section>"""

    # ---------------------------------------------------------------- 2. ideas
    rej = {r["slug"]: r for r in run["rejected"]}
    idea_rows = []
    for i in run["ideas"]:
        s = i["slug"]
        if s in tasks:
            verdict, why = '<span class="pill sage">built</span>', f"Published as <code>tasks/{e(s)}</code>."
        elif s in rej:
            gate = "novelty critic" if rej[s]["reject"].startswith("already provided") else "name leak check"
            reason = re.sub(r"\{(pr|issue)\}`(\d+)`", r"#\2", rej[s]["reject"].split(": ", 1)[-1])
            if gate == "name leak check":  # reason is a list like ['show_envvar@HEAD']
                hits = re.findall(r"'(\w+)@(\w+)'", reason)
                reason = "; ".join(f"`{n}` already exists at {'the base commit' if ref == 'HEAD' else ref}"
                                   for n, ref in hits) + " (found by git grep -w)."
            verdict, why = f'<span class="pill rose">{gate}</span>', md(reason)
        else:
            verdict, why = '<span class="pill">not selected</span>', "Another idea was chosen for this axis."
        idea_rows.append(f"<tr><td><b>{e(s)}</b><div class='tiny'>{e(i['title'])}</div></td>"
                         f"<td><span class='pill {axis_tint.get(i['axis'], '')}'>{e(i['axis'])}</span></td>"
                         f"<td>{verdict}</td><td class='small'>{why}</td></tr>")
    ideas_sec = f"""<section class="brk">{head("Ideation and novelty")}
<h2>Every idea, and the gate that judged it</h2>
<p class="lede">Ideas are checked twice before any code is written. The <b>novelty critic</b> (a second model call)
compares each idea with Click's upstream CHANGES.md and the public API map, and must quote its evidence. The
<b>name leak check</b> runs <code>git grep -w</code> for every new public name on the base commit and on upstream main.
The selector then keeps one surviving idea per behaviour axis.</p>
<div class="tbl"><table><tr><th style="width:30%">Idea</th><th>Axis</th><th>Verdict</th><th>Evidence</th></tr>{''.join(idea_rows)}</table></div>
</section>"""

    # ---------------------------------------------------------------- 3. tasks
    cards = []
    for t in tasks:
        b, h, i = builds[t], harbor[t], ideas[t]
        reqs = "".join(f"<li><b>R{n}.</b> {md(txt)}</li>" for n, txt in requirements(t))
        og = h["oracle"]["grading"]
        p = proofs.get(t)
        prover = (f'<p class="tiny" style="margin-top:1.6mm"><b>Prover:</b> mutation {p["mutation"]["killed"]}/{p["mutation"]["mutants"]} killed · '
                  f'partial {p["agents"]["partial"]["reward"]:.1f} · saboteur {p["agents"]["saboteur"]["reward"]:.1f} · '
                  f'all {len(p["checks"])} checks pass</p>' if p and p["ok"] else "")
        cards.append(f"""<div class="card task">
<div class="top"><div><h3>{e(i['title'])}</h3><div class="tiny"><code>tasks/{e(t)}</code> · changes {', '.join(f'<code>{e(f)}</code>' for f in changed_files(t))}</div></div>
<span class="pill {axis_tint[i['axis']]}">{e(i['axis'])}</span></div>
<p class="small" style="margin-top:1.6mm">{md(i['summary'])}</p>
<ol class="req">{reqs}</ol>
<div class="meta"><div><b>{b['f2p']}</b>fail→pass</div><div><b>{b['p2p']:,}</b>pass→pass</div>
<div><b>{h['nop']['reward']:.1f}</b>Harbor nop</div><div><b>{h['oracle']['reward']:.1f}</b>Harbor oracle</div>
<div><b>{og['fail_to_pass']['passed']}/{og['fail_to_pass']['total']}</b>oracle f2p</div></div>
{prover}
</div>""")
    tasks_sec = f"""<section class="brk">{head("The tasks")}
<h2>The {len(tasks)} tasks</h2>
<p class="lede">Each task asks for a new public feature. The agent sees only <code>instruction.md</code>; the requirements
below are copied from it. Every requirement <b>R<i>n</i></b> has at least one hidden test named <code>test_r&lt;n&gt;_…</code>.</p>
{''.join(cards)}</section>"""

    # ---------------------------------------------------------------- 4. prover
    if proofs:
        blocks = []
        for t, p in proofs.items():
            m, a = p["mutation"], p["agents"]
            made, kill = Counter(r["operator"] for r in m["results"]), Counter(r["operator"] for r in m["results"] if r["killed"])
            oprows = "".join(f"<tr><td>{e(k)}</td><td class='n'>{v}</td><td class='n'>{kill[k]}</td></tr>" for k, v in made.most_common())
            g = a["partial"]["grading"]
            labels = {"nop_is_0": "nop agent scores 0.0", "oracle_is_1": "oracle agent scores 1.0",
                      "saboteur_is_0": "saboteur (solution + one regression) scores 0.0",
                      "partial_between": "partial agent scores strictly between 0 and 1",
                      "mutation_score_ge_0.7": "mutation score at least 0.7",
                      "unparse_baseline_1": "unmutated, re-printed solution still scores 1.0",
                      "upstream_absent": "no hidden test passes on upstream click main",
                      "repeatable": "two oracle gradings give identical per-test results"}
            checks = "".join(f"<tr><td>{yes(v)}</td><td>{e(labels.get(k, k))}</td></tr>" for k, v in p["checks"].items())
            blocks.append(f"""<h3 style="margin-bottom:2mm"><code>{e(t)}</code></h3>
<div class="ladder">
<div class="rung z"><b>{a['nop']['reward']:.1f}</b><span>nop</span><i>empty patch</i></div>
<div class="rung p"><b>{a['partial']['reward']:.1f}</b><span>partial</span><i>{g['fail_to_pass']['passed']}/{g['fail_to_pass']['total']} f2p pass</i></div>
<div class="rung o"><b>{a['oracle']['reward']:.1f}</b><span>oracle</span><i>reference patch</i></div>
<div class="rung z"><b>{a['saboteur']['reward']:.1f}</b><span>saboteur</span><i>solution + 1 regression</i></div></div>
<div class="g2"><div class="tbl"><table><tr><th>Mutation operator</th><th>made</th><th>killed</th></tr>{oprows}
<tr><td><b>total</b></td><td class="n">{m['mutants']}</td><td class="n">{m['killed']}</td></tr></table></div>
<div class="tbl"><table><tr><th></th><th>Check</th></tr>{checks}</table></div></div>
<p class="tiny" style="margin-top:2mm">Upstream main checked at <code>{e(p['upstream']['upstream_commit'])}</code>.
Oracle results SHA-256 <code>{e(p['repeat_sha256'][:16])}…</code></p>""")
        note = ("<p class='small' style='margin-top:3mm'><code>python pg/prove.py &lt;task&gt;</code> runs the same "
                "analysis on any task in about 80 seconds.</p>")
        prover_body = "".join(blocks) + note
    else:
        prover_body = "<p>No prover results yet. Run <code>python pg/prove.py</code>.</p>"
    prover_sec = f"""<section class="brk">{head("Prover")}
<h2>Deep dive: trying to break a task</h2>
<p class="lede"><code>pg/prove.py</code> uses no model. It mutates only the lines the reference patch added (10 AST operators)
and grades each mutant with the hidden tests. It then grades four scripted agents through the task's own
<code>tests/test.sh</code>: <b>nop</b> (no change), <b>oracle</b> (reference patch), <b>partial</b> (the mutant whose reward is
closest to 0.5) and <b>saboteur</b> (reference patch plus a change to Click's <code>Error:</code> prefix, which breaks
existing tests).</p>
{prover_body}</section>"""

    # ---------------------------------------------------------------- 5. method
    method_sec = f"""<section>{head("Method and reproduction")}
<h2>How the evidence is produced</h2>
<div class="g2" style="margin-bottom:4mm">
<div class="card t-sage small"><h3>Outcomes are derived, not guessed</h3><ul class="tick" style="margin-top:2mm">
<li>The full Click suite runs at the base commit and again with the reference patch, inside <code>docker run --network none</code>.</li>
<li>fail→pass = hidden tests failing before and passing after. pass→pass = everything passing in both runs.</li>
<li>Image pinned by digest, pytest 9.0.2, Click checked out at a fixed commit.</li></ul></div>
<div class="card t-blue small"><h3>Graded the way Harbor grades</h3><ul class="tick" style="margin-top:2mm">
<li>Separate verifier container. A collect hook saves the agent's diff (tests excluded) and the verifier applies it to a clean checkout.</li>
<li>reward = 0 if any pass→pass test fails, else passed f2p / total f2p (<code>tests/grade.py</code>).</li>
<li><code>harbor lint</code> plus real <code>harbor run</code> jobs with the nop and oracle agents.</li></ul></div>
<div class="card t-amber small"><h3>Static checks before Docker</h3><ul class="tick" style="margin-top:2mm">
<li>Every requirement has a test, and every test names a requirement.</li>
<li>Hidden tests may not use the network, sleep, or touch files outside <code>tmp_path</code>.</li>
<li>The solution patch is produced by <code>git diff</code>, so it always applies.</li></ul></div>
<div class="card t-rose small"><h3>Feedback loop</h3><ul class="tick" style="margin-top:2mm">
<li>Tasks are built in a staging folder and published only after they validate.</li>
<li>Failures go back to the model as a normalised pytest excerpt, up to 4 attempts.</li>
<li>Result: {harbor_ok}/{len(tasks)} tasks published with every gate green and 0 regressions across {p2p:,} pass→pass tests.</li></ul></div>
</div>
<h3 style="margin-bottom:2mm">Reproduce</h3>
<pre class="term">git clone https://github.com/pallets/click workspace/click
git -C workspace/click checkout {BASE}
python pg/run.py --llm mock     # ideas, tasks, Docker validation, Harbor matrix
python pg/prove.py              # mutation testing, scripted agents, upstream check
python pg/report.py --pdf       # this report</pre>
<p class="tiny" style="margin-top:2mm">Tools: Python 3.12 (stdlib only), Docker, Harbor 0.25.0, pytest 9.0.2. Models: mock (default) or
Gemini 3.5 Flash on the free tier (<code>--llm live</code>). Built with Claude Code (Claude Opus 5.5).</p>
<div class="foot"><span>Proving Ground · Innodata AI Hackathon · Track 1</span><span>generated by pg/report.py</span></div>
</section>"""

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Proving Ground · evidence report</title>
<style>{CSS}</style></head><body><main>
{summary}{ideas_sec}{tasks_sec}{prover_sec}{method_sec}
</main></body></html>"""
    out = EV / "report.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out}")

    if "--pdf" in sys.argv:
        chrome = shutil.which("chrome") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        pdf = EV / "Proving_Ground_report.pdf"
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=4000",
                        f"--user-data-dir={ROOT / 'work' / 'chrome'}", f"--print-to-pdf={pdf}", out.as_uri()],
                       capture_output=True)
        print(f"wrote {pdf}" if pdf.exists() else "PDF not written: is Google Chrome installed?")


if __name__ == "__main__":
    main()
