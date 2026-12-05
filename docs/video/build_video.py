"""Generate the Proving Ground screen-recording film (index.html) from the real repo files.

  python docs/video/build_video.py
  cd docs/video && npx hyperframes check && npx hyperframes render

One continuous take on one desktop: a terminal, a code editor and a browser, a cursor and a
screen-recorder zoom camera. Every line shown in the terminal or editor is read from a real file
or log in this repo; the browser shows real renders of the deck and the evidence report.
The voice is the clock: assets/vo/<scene>.wav (Kokoro af_heart), durations in assets/vo/durations.json.
"""

import html
import json
import re
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
e = html.escape

SCRIPT = {s["id"]: s["text"] for s in json.loads((HERE / "script.json").read_text())}
VO = json.loads((HERE / "assets" / "vo" / "durations.json").read_text())
TASK = ROOT / "tasks" / "option-conflicts-with"

# ------------------------------------------------------------------ geometry (desktop px)
TERM = dict(x=70, y=58, w=1180, h=905)
EDIT = dict(x=330, y=40, w=1530, h=950)
BROW = dict(x=170, y=34, w=1580, h=968)
TITLE_H = 44
T_FS, T_LH = 23, 34          # terminal font size / line height
T_PAD = 22
T_COLS = 80
T_ROWS = (TERM["h"] - TITLE_H - 2 * T_PAD) // T_LH
E_FS, E_LH = 21, 33          # editor font size / line height
SIDEBAR = 310
GUTTER = 74
E_TOP = TITLE_H + 40 + 30    # title bar + tabs + breadcrumb
E_COLS = 92
E_ROWS = (EDIT["h"] - E_TOP - 16) // E_LH
B_TOP = TITLE_H + 50         # title/tab bar + toolbar
CHAR_T = 0.034               # seconds per typed character

js = []        # timeline statements
els = []       # extra html (notes, overlays)
audio = []     # <audio> tags
uid = [0]


def nid(p):
    uid[0] += 1
    return f"{p}{uid[0]}"


def at(t):
    return f"{t:.3f}"


# ------------------------------------------------------------------ camera, cursor, windows
cam_state = dict(s=1.0, x=0.0, y=0.0)


def zoom(t, px=960, py=540, s=1.0, dur=0.9):
    """Screen-recorder zoom: scale s with desktop point (px, py) brought to the frame centre (clamped)."""
    x = min(0.0, max(1920 - 1920 * s, 960 - px * s))
    y = min(0.0, max(1080 - 1080 * s, 540 - py * s))
    js.append(f'tl.to("#cam",{{x:{x:.1f},y:{y:.1f},scale:{s:.3f},duration:{dur},ease:"power3.inOut"}},{at(t)});')
    cam_state.update(s=s, x=x, y=y)


cur = dict(x=1500.0, y=700.0)


def move(t, x, y, dur=0.7):
    js.append(f'tl.to("#cursor",{{x:{x},y:{y},duration:{dur},ease:"power2.inOut"}},{at(t)});')
    cur.update(x=x, y=y)
    return t + dur


def click(t):
    js.append(f'tl.to("#cursor-a",{{scale:0.8,duration:0.06,ease:"power2.out"}},{at(t)});'
              f'tl.to("#cursor-a",{{scale:1,duration:0.1,ease:"power2.out"}},{at(t + 0.06)});'
              f'tl.set("#ring",{{x:{cur["x"] - 22},y:{cur["y"] - 22},scale:0.3,opacity:0.9}},{at(t)});'
              f'tl.to("#ring",{{scale:1.4,opacity:0,duration:0.42,ease:"power2.out"}},{at(t + 0.01)});')
    sfx(t, "click", 0.55)


z_top = [10]


def focus(t, win, first=False):
    z_top[0] += 1
    js.append(f'tl.set("#{win}",{{zIndex:{z_top[0]}}},{at(t)});')
    if first:
        js.append(f'tl.fromTo("#{win}",{{opacity:0,scale:0.97}},{{opacity:1,scale:1,duration:0.22,ease:"power2.out"}},{at(t)});')
    js.append(f'tl.set(".tb-on",{{opacity:0}},{at(t)});tl.set("#tbon-{win}",{{opacity:1}},{at(t)});')


TB = {"term": 890, "edit": 960, "brow": 1030}   # taskbar icon centres (x); y = 1054


TREE_IDX = {"summary": 3, "proof": 4, "instr": 7, "patch": 10, "tests": 12, "changes": 14, "readme": 15}


def tree_xy(key):
    return EDIT["x"] + 120, EDIT["y"] + TITLE_H + 12 + 31 + TREE_IDX[key] * 30 + 15


def open_from_taskbar(t, win, first=False):
    t = move(t, TB[win], 1054, 0.75)
    click(t + 0.05)
    focus(t + 0.12, win, first)
    return t + 0.4


def sfx(t, name, vol):
    i = nid("sfx")
    dur = {"click": 0.4, "keys": 2.4, "whoosh": 2.0}[name]
    audio.append(f'<audio id="{i}" class="clip" src="assets/sfx/{name}.mp3" data-start="{t:.3f}" '
                 f'data-duration="{dur}" data-volume="{vol}"></audio>')


def note(t, x, y, text, hold, rot=-2):
    """Hand-written annotation (Caveat), written left to right, then lifted."""
    i = nid("note")
    els.append(f'<div id="{i}" class="note" style="left:{x}px;top:{y}px;transform:rotate({rot}deg)">{e(text)}</div>')
    js.append(f'tl.fromTo("#{i}",{{clipPath:"inset(0 100% 0 0)",opacity:1}},{{clipPath:"inset(0 0% 0 0)",duration:0.55,ease:"power1.inOut"}},{at(t)});'
              f'tl.to("#{i}",{{opacity:0,duration:0.25}},{at(t + hold)});')


def box(t, x, y, w, h, hold):
    """Marker box over a screenshot region (amber band, like the marker in the editor)."""
    i = nid("box")
    els.append(f'<div id="{i}" class="hbox" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div>')
    js.append(f'tl.fromTo("#{i}",{{scaleX:0,opacity:1}},{{scaleX:1,duration:0.35,ease:"power2.out"}},{at(t)});'
              f'tl.to("#{i}",{{opacity:0,duration:0.3}},{at(t + hold)});')


# ------------------------------------------------------------------ syntax colouring
def span(cls, s):
    return f'<span class="{cls}">{e(s)}</span>' if cls else e(s)


def hl_md(s):
    if s.startswith("#"):
        return span("md-h", s)
    out, pos = [], 0
    for m in re.finditer(r"`[^`]*`|\*\*[^*]+\*\*", s):
        out.append(e(s[pos:m.start()]))
        out.append(span("md-c" if m.group().startswith("`") else "md-b", m.group()))
        pos = m.end()
    out.append(e(s[pos:]))
    return "".join(out)


PY_KW = r"\b(def|import|from|return|assert|for|if|in|not|is|with|as|class|None|True|False|and|or|lambda|next)\b"


def hl_py(s):
    out, pos = [], 0
    for m in re.finditer(r"#.*$|\"[^\"]*\"|'[^']*'|@[\w.]+|" + PY_KW, s):
        g = m.group()
        cls = "py-c" if g.startswith("#") else "py-s" if g[0] in "\"'" else "py-d" if g.startswith("@") else "py-k"
        out.append(e(s[pos:m.start()]))
        out.append(span(cls, g))
        pos = m.end()
    out.append(e(s[pos:]))
    return "".join(out)


def hl_json(s):
    out, pos = [], 0
    for m in re.finditer(r'"[^"]*"\s*:|"[^"]*"|\b(true|false|null)\b|-?\d+(\.\d+)?', s):
        g = m.group()
        cls = "js-k" if g.endswith(":") else "js-s" if g.startswith('"') else "js-n"
        out.append(e(s[pos:m.start()]))
        out.append(span(cls, g))
        pos = m.end()
    out.append(e(s[pos:]))
    return "".join(out)


def hl_diff(s):
    if s.startswith("+") and not s.startswith("+++"):
        return span("df-a", s)
    if s.startswith("-") and not s.startswith("---"):
        return span("df-r", s)
    if s.startswith("@@"):
        return span("df-h", s)
    return span("df-m" if s.startswith(("diff", "index", "---", "+++")) else "", s)


HL = {"md": hl_md, "py": hl_py, "json": hl_json, "diff": hl_diff, "txt": lambda s: e(s)}


# ------------------------------------------------------------------ editor documents
docs_html = []
docs = {}


def doc(key, path_label, lines, lang, first_no=1):
    """Pre-wrap real file lines into rows; remember the row of each source line for scrolling and marking."""
    rows, row_of = [], {}
    for k, line in enumerate(lines):
        n = first_no + k
        row_of[n] = len(rows)
        indent = len(line) - len(line.lstrip(" "))
        parts = textwrap.wrap(line, E_COLS, subsequent_indent=" " * (indent + 2), drop_whitespace=False,
                              replace_whitespace=False) or [""]
        for j, p in enumerate(parts):
            rows.append((n if j == 0 else None, p))
    did = f"doc-{key}"
    html_rows = []
    for r, (n, text) in enumerate(rows):
        html_rows.append(f'<div class="row" style="top:{r * E_LH}px"><span class="gut">{n or ""}</span>'
                         f'<span id="{did}-m{r}" class="mark"></span><span class="code">{HL[lang](text) or "&nbsp;"}</span></div>')
    docs_html.append(f'<div id="{did}" class="doc"><div id="{did}-in" class="doc-in" style="height:{len(rows) * E_LH}px">'
                     + "".join(html_rows) + "</div></div>")
    docs[key] = dict(id=did, rows=rows, row_of=row_of, label=path_label, scroll=0)


cur_doc = [None]
crumbs = {}


def show_doc(t, key, crumb, top_line=None):
    d = docs[key]
    if cur_doc[0]:
        js.append(f'tl.set("#{docs[cur_doc[0]]["id"]}",{{opacity:0}},{at(t)});')
    js.append(f'tl.set("#{d["id"]}",{{opacity:1}},{at(t)});')
    crumbs[key] = crumb
    js.append(f'tl.set(".tab,.crumb,.tree-hl",{{opacity:0}},{at(t)});'
              f'tl.set("#tab-{key},#crumb-{key},#trhl-{key}",{{opacity:1}},{at(t)});')
    cur_doc[0] = key
    if top_line is not None:
        scroll_doc(t, top_line, dur=0)


def scroll_doc(t, top_line, dur=0.6):
    d = docs[cur_doc[0]]
    r = d["row_of"][top_line]
    d["scroll"] = r
    y = -r * E_LH
    if dur:
        js.append(f'tl.to("#{d["id"]}-in",{{y:{y},duration:{dur},ease:"power2.inOut"}},{at(t)});')
    else:
        js.append(f'tl.set("#{d["id"]}-in",{{y:{y}}},{at(t)});')


def row_xy(line):
    """Desktop coordinates of the start of a source line in the current doc (after scrolling)."""
    d = docs[cur_doc[0]]
    r = d["row_of"][line] - d["scroll"]
    return EDIT["x"] + SIDEBAR + GUTTER + 20, EDIT["y"] + E_TOP + r * E_LH + E_LH / 2


def mark(t, line, n_rows=1, hold=3.0):
    d = docs[cur_doc[0]]
    r0 = d["row_of"][line]
    for r in range(r0, r0 + n_rows):
        js.append(f'tl.fromTo("#{d["id"]}-m{r}",{{scaleX:0,opacity:1}},{{scaleX:1,duration:0.3,ease:"power2.out"}},{at(t + 0.08 * (r - r0))});'
                  f'tl.to("#{d["id"]}-m{r}",{{opacity:0,duration:0.3}},{at(t + hold)});')


# ------------------------------------------------------------------ terminal
term_blocks = []
term = dict(block=None, rows=0, html=[], t=0.0)
PROMPT = "❯"


def term_new(t):
    """Start a fresh screen (like `clear`)."""
    if term["block"]:
        term_blocks.append((term["block"], term["html"]))
        js.append(f'tl.set("#{term["block"]}",{{opacity:0}},{at(t)});')
    term.update(block=nid("tb"), rows=0, html=[])
    js.append(f'tl.set("#{term["block"]}",{{opacity:1,y:0}},{at(t)});')


def term_scroll(t):
    over = term["rows"] - T_ROWS
    if over > 0:
        js.append(f'tl.set("#{term["block"]}",{{y:{-over * T_LH}}},{at(t)});')


def term_row(t, inner, cls="", rid=None):
    rid = rid or nid("tr")
    term["html"].append(f'<div id="{rid}" class="trow {cls}" style="top:{term["rows"] * T_LH}px">'
                        f'<span id="{rid}-m" class="tmark"></span><span class="ttxt">{inner}</span></div>')
    term["rows"] += 1
    js.append(f'tl.set("#{rid}",{{opacity:1}},{at(t)});')
    term_scroll(t)
    return rid


def term_print(t, lines, gap=0.08, cls_fn=None):
    """Print real output lines; long lines wrap at the terminal width. Returns ({line: row id}, end time)."""
    ids = {}
    for line in lines:
        cls = cls_fn(line) if cls_fn else ""
        parts = textwrap.wrap(line, T_COLS, drop_whitespace=False, replace_whitespace=False) or [""]
        for j, p in enumerate(parts):
            rid = term_row(t, e(p) or "&nbsp;", cls)
            if j == 0:
                ids[line] = rid
        t += gap
    return ids, t


def term_type(t, cmd):
    """Prompt, then the command typed one character at a time. Returns the time Enter lands."""
    rid = nid("tr")
    chars = "".join(f'<span id="{rid}c{k}" class="ch">{e(c)}</span>' for k, c in enumerate(cmd))
    term_row(t, f'<span class="pr">{PROMPT}</span> {chars}<span id="{rid}-caret" class="caret"></span>', rid=rid)
    for k in range(len(cmd)):
        js.append(f'tl.set("#{rid}c{k}",{{opacity:1}},{at(t + 0.25 + k * CHAR_T)});')
    end = t + 0.25 + len(cmd) * CHAR_T
    sfx(t + 0.25, "keys", 0.22) if len(cmd) * CHAR_T > 0.5 else None
    js.append(f'tl.set("#{rid}-caret",{{opacity:0}},{at(end + 0.15)});')
    return end + 0.2


def term_mark(t, rid, hold=3.0):
    js.append(f'tl.fromTo("#{rid}-m",{{scaleX:0,opacity:1}},{{scaleX:1,duration:0.3,ease:"power2.out"}},{at(t)});'
              f'tl.to("#{rid}-m",{{opacity:0,duration:0.3}},{at(t + hold)});')


def term_row_xy(rid):
    """Desktop y of a terminal row given the current block scroll."""
    for k, h in enumerate(term["html"]):
        if f'id="{rid}"' in h:
            r = k - max(0, term["rows"] - T_ROWS)
            return TERM["x"] + T_PAD + 300, TERM["y"] + TITLE_H + T_PAD + r * T_LH + T_LH / 2
    return TERM["x"] + 500, TERM["y"] + 400


def log_cls(line):
    if "PASS" in line or line.strip().startswith("2444 passed") or ": OK" in line or re.match(r"^\d+ passed", line):
        return "ok"
    if re.match(r"^\d+ failed", line):
        return "fl"
    if line.startswith("["):
        return "hd"
    return ""


# ------------------------------------------------------------------ browser
pages = {"deck01": "assets/shots/deck01.png", "report": "assets/shots/report.png", "deck12": "assets/shots/deck12.png"}
URL = {"deck01": "file:///proving-ground/docs/deck/index.html#1", "report": "file:///proving-ground/evidence/report.html",
       "deck12": "file:///proving-ground/docs/deck/index.html#12"}
TABT = {"deck01": "Proving Ground · solution deck", "report": "Proving Ground · evidence report",
        "deck12": "Proving Ground · solution deck"}
cur_page = [None]
REPORT_SCALE = BROW["w"] / 1500


def show_page(t, key, y=0):
    if cur_page[0]:
        js.append(f'tl.set("#pg-{cur_page[0]}",{{opacity:0}},{at(t)});')
    js.append(f'tl.set("#pg-{key}",{{opacity:1,y:{-y}}},{at(t)});'
              f'tl.set(".url,.btab",{{opacity:0}},{at(t)});tl.set("#url-{key},#btab-{key}",{{opacity:1}},{at(t)});')
    cur_page[0] = key


def scroll_page(t, y, dur=0.9):
    js.append(f'tl.to("#pg-{cur_page[0]}",{{y:{-y},duration:{dur},ease:"power2.inOut"}},{at(t)});')


# ------------------------------------------------------------------ real content
instr = (TASK / "instruction.md").read_text(encoding="utf-8").splitlines()
test_src = next((TASK / "tests" / "feature").glob("*.py")).read_text(encoding="utf-8").splitlines()
patch = (TASK / "solution" / "solution.patch").read_text(encoding="utf-8").splitlines()
changes = (ROOT / "workspace" / "click" / "CHANGES.md").read_text(encoding="utf-8").splitlines()
summary = (ROOT / "evidence" / "run_summary.json").read_text(encoding="utf-8").splitlines()
proof = (ROOT / "evidence" / "proof" / "option-conflicts-with.json").read_text(encoding="utf-8").splitlines()
readme = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
runlog = (ROOT / "evidence" / "pipeline_run.log").read_text(encoding="utf-8").splitlines()
job = ROOT / "evidence" / "jobs"
oracle_log = (job / "option-conflicts-with__oracle" / "job.log").read_text(encoding="utf-8").splitlines()
nop_reward = next((job / "option-conflicts-with__nop").glob("*/verifier/reward.txt")).read_text().strip()
oracle_reward = next((job / "option-conflicts-with__oracle").glob("*/verifier/reward.txt")).read_text().strip()


def find(lines, needle, start=0):
    for i in range(start, len(lines)):
        if needle in lines[i]:
            return i + 1
    raise ValueError(needle)


doc("changes", "workspace/click/CHANGES.md", changes[499:560], "md", 500)
doc("summary", "evidence/run_summary.json", summary[129:200], "json", 130)
doc("instr", "tasks/option-conflicts-with/instruction.md", instr, "md")
doc("tests", "tasks/option-conflicts-with/tests/feature/test_pg_option_conflicts_with.py", test_src, "py")
doc("patch", "tasks/option-conflicts-with/solution/solution.patch", patch, "diff")
doc("proof", "evidence/proof/option-conflicts-with.json", proof, "json")
doc("readme", "README.md", readme[:40], "md")

# Pipeline log: the real lines, keeping each task's validated pair (the run's earlier attempts are left out).
log_keep, skip_to = [], -1
for i, line in enumerate(runlog):
    if i <= skip_to:
        continue
    if re.search(r"attempt \d+ .*problem", line):
        log_keep = log_keep[:-2]          # drop the pair of pytest lines that belonged to that attempt
        continue
    if re.search(r"^\s+attempt \d+ ", line):
        continue                          # attempt counters are bookkeeping, not output the film explains
    log_keep.append(line)

# ================================================================== SCENES
t = 0.0
VSTART = {}


def voice(scene, t0):
    VSTART[scene] = t0
    audio.append(f'<audio id="vo-{scene}" class="clip" src="assets/vo/{scene}.wav" data-start="{t0:.3f}" '
                 f'data-duration="{VO[scene]:.3f}" data-volume="1"></audio>')
    return t0 + VO[scene]


def cue(scene, phrase):
    txt = SCRIPT[scene]
    k = txt.index(phrase)
    return VSTART[scene] + VO[scene] * k / len(txt)


# ---------------------------------------------------------------- 1 hook
show_doc(0, "readme", "README.md", top_line=1)
focus(0, "term")
term_new(0)
zoom(0, 640, 420, 1.22, dur=0.01)
t_enter = term_type(0.15, "ls tasks")
_, t2 = term_print(t_enter, sorted(p.name for p in (ROOT / "tasks").iterdir() if p.is_dir()), gap=0.05)
t_end = voice("hook", 0.6)
t3 = term_type(t2 + 0.25, "tree tasks/option-conflicts-with")
tree = ["tasks/option-conflicts-with", "├── environment", "│   └── Dockerfile", "├── instruction.md", "├── solution",
        "│   ├── solution.patch", "│   └── solve.sh", "├── task.toml", "└── tests", "    ├── fail_to_pass.json",
        "    ├── feature", "    │   └── test_pg_option_conflicts_with.py", "    ├── grade.py", "    ├── pass_to_pass.json",
        "    ├── pg_collect.py", "    └── test.sh", "", "4 directories, 11 files"]
ids, _ = term_print(t3, tree, gap=0.045)
term_mark(cue("hook", "a feature request"), ids["├── instruction.md"], hold=4.2)
term_mark(cue("hook", "a hidden test suite"), ids["    ├── feature"], hold=3.3)
term_mark(cue("hook", "a hidden test suite") + 0.15, ids["    │   └── test_pg_option_conflicts_with.py"], hold=3.2)
term_mark(cue("hook", "a reference solution"), ids["│   ├── solution.patch"], hold=2.6)
zoom(t3 + 0.1, 600, 560, 1.35, dur=1.0)
zoom(cue("hook", "But who checks"), 960, 540, 1.0, dur=1.1)
t = t_end + 0.5

# ---------------------------------------------------------------- 2 gap
t1 = move(t, 1560, 640, 0.7)
click(t1)
focus(t1 + 0.05, "edit")
show_doc(t1 + 0.05, "changes", "workspace › click › CHANGES.md › Version 8.2.0", top_line=522)
t_end = voice("gap", t1 + 0.5)
scroll_doc(t1 + 1.2, 526, dur=1.4)
x, y = row_xy(539)
move(t1 + 1.4, x + 300, y - 120, 1.2)
zoom(cue("gap", "Ask a model"), x + 330, y + 20, 1.45)
move(cue("gap", "Ask a model"), x + 560, y + 70, 0.8)
mark(cue("gap", "Click's Choice"), 539, 2, hold=6.5)
note(cue("gap", "since version"), x + 330, y + 86, "already in Click 8.2  (#2796)", hold=4.2)
zoom(cue("gap", "That task is"), 1100, 520, 1.0, dur=1.0)
t = t_end + 0.5

# ---------------------------------------------------------------- 3 reveal
t1 = open_from_taskbar(t, "brow", first=True)
show_page(t1 - 0.3, "deck01")
t_end = voice("reveal", t1 + 0.5)
zoom(cue("reveal", "This is"), 700, 330, 1.3, dur=1.2)
move(cue("reveal", "A task factory") - 0.4, 820, 420, 1.0)
zoom(cue("reveal", "that only ships"), 640, 360, 1.38, dur=1.0)
zoom(t_end + 0.1, 960, 540, 1.0, dur=0.8)
t = t_end + 0.7

# ---------------------------------------------------------------- 4 run
t1 = open_from_taskbar(t, "term")
term_new(t1)
t_enter = term_type(t1 + 0.1, "python pg/run.py --llm mock")
zoom(t1 + 0.1, 520, 300, 1.3, dur=0.8)
t_end = voice("run", t1 + 0.4)
run_ids, _ = term_print(t_enter + 0.2, log_keep[:2], gap=0.4, cls_fn=log_cls)
move(cue("run", "It maps") - 0.2, 760, 260, 1.0)
zoom(cue("run", "It maps"), 600, 330, 1.38, dur=1.6)
ids3, _ = term_print(cue("run", "asks a model"), log_keep[2:3], cls_fn=log_cls)
move(cue("run", "across five") - 0.2, 980, 300, 0.9)
run_ids.update(ids3)
ids4, _ = term_print(cue("run", "staging folder"), log_keep[3:4], cls_fn=log_cls)
run_ids.update(ids4)
t = t_end + 0.4

# ---------------------------------------------------------------- 5 novelty
t_end = voice("novelty", t + 0.3)
rid = run_ids[log_keep[2]]
tx, ty = term_row_xy(rid)
zoom(t + 0.1, tx + 260, ty, 1.55)
term_mark(t + 0.4, rid, hold=3.0)
t1 = open_from_taskbar(cue("novelty", "A critic") - 0.3, "edit")
zoom(t1 - 0.6, 960, 540, 1.0, dur=0.6)
show_doc(t1, "summary", "evidence › run_summary.json › rejected", top_line=132)
l_crit = find(summary, '"reject": "already provided: CHANGES.md: `Choice`')
x, y = row_xy(l_crit)
zoom(cue("novelty", "has to quote"), x + 520, y + 10, 1.4)
mark(cue("novelty", "has to quote"), l_crit, 2, hold=3.4)
l_leak = find(summary, "show_envvar@HEAD")
scroll_doc(cue("novelty", "Then git grep") - 0.2, l_leak - 14)
x2, y2 = row_xy(l_leak)
zoom(cue("novelty", "Then git grep"), x2 + 360, y2, 1.45)
mark(cue("novelty", "every new name"), l_leak, 1, hold=3.2)
note(cue("novelty", "every new name") + 0.3, x2 + 40, y2 + 40, "show_envvar is already in core.py", hold=3.6, rot=-1.5)
zoom(cue("novelty", "Four look-alike"), 960, 540, 1.0)
t = t_end + 0.5

# ---------------------------------------------------------------- 6 instruction
TREE_Y = {"instr": 0, "tests": 0, "patch": 0}
t1 = move(t, *tree_xy("instr"), 0.75)
click(t1)
show_doc(t1 + 0.1, "instr", "tasks › option-conflicts-with › instruction.md", top_line=1)
t_end = voice("instruction", t1 + 0.5)
x, y = row_xy(1)
zoom(t1 + 0.2, 1200, 380, 1.3)
note(cue("instruction", "The agent sees"), 1250, EDIT["y"] + E_TOP + E_LH * 1 - 6, "the only file the agent sees", hold=4.0)
for k, rn in enumerate(["R1", "R2", "R3", "R4"]):
    mark(cue("instruction", "R1 to R4") + k * 0.35, find(instr, f"**{rn}.**"), 1, hold=2.6 - k * 0.2)
zoom(cue("instruction", "R1 to R4") - 0.2, 1150, 560, 1.15)
t = t_end + 0.5

# ---------------------------------------------------------------- 7 tests
t1 = move(t, *tree_xy("tests"), 0.7)
click(t1)
show_doc(t1 + 0.1, "tests", "tests › feature › test_pg_option_conflicts_with.py", top_line=28)
t_end = voice("tests", t1 + 0.5)
move(t1 + 0.8, 1250, 560, 1.3)
l_t2 = find(test_src, "def test_r2_conflict_is_usage_error_any_order")
x, y = row_xy(l_t2)
zoom(cue("tests", "R2 becomes") - 0.3, x + 400, y + 60, 1.4)
mark(cue("tests", "test r2"), l_t2, 1, hold=4.0)
mark(cue("tests", "test r2") + 0.6, find(test_src, "cannot be used together with '-j'"), 1, hold=3.4)
note(cue("tests", "If a requirement"), x + 640, y - 70, "R2 → test_r2_…", hold=3.0, rot=-2.5)
zoom(cue("tests", "goes back"), 960, 540, 1.0)
t = t_end + 0.4

# ---------------------------------------------------------------- 8 patch
t1 = move(t, *tree_xy("patch"), 0.7)
click(t1)
l_chk = find(patch, "+    def _check_conflicts")
show_doc(t1 + 0.1, "patch", "solution › solution.patch", top_line=6)
t_end = voice("patch", t1 + 0.5)
x, y = row_xy(find(patch, "+        if not ctx.resilient_parsing"))
zoom(t1 + 0.3, x + 420, y + 120, 1.3)
mark(cue("patch", "a real patch"), find(patch, "+        if not ctx.resilient_parsing"), 2, hold=2.6)
mark(cue("patch", "produced by git diff"), l_chk, 2, hold=2.4)
t = t_end + 0.5

# ---------------------------------------------------------------- 9 docker
t1 = open_from_taskbar(t, "term")
zoom(t1 - 0.2, 960, 540, 1.0, dur=0.5)
t_end = voice("docker", t1 + 0.3)
start = 4
oc = log_keep.index("  -> option-conflicts-with [cross-parameter-rules]")
_, tt = term_print(t1 + 0.1, log_keep[start:oc], gap=0.75, cls_fn=log_cls)   # byte-size block
ids, _ = term_print(cue("docker", "runs twice") - 0.3, log_keep[oc:oc + 1], cls_fn=log_cls)
ids_b, _ = term_print(cue("docker", "At the base commit"), log_keep[oc + 1:oc + 2], cls_fn=log_cls)
ids_p, _ = term_print(cue("docker", "With the patch"), log_keep[oc + 2:oc + 3], gap=0.5, cls_fn=log_cls)
r_base, r_pass = ids_b[log_keep[oc + 1]], ids_p[log_keep[oc + 2]]
bx, by = term_row_xy(r_base)
zoom(cue("docker", "At the base commit") - 0.2, bx + 220, by + 10, 1.6)
term_mark(cue("docker", "the ten hidden"), r_base, hold=5.0)
term_mark(cue("docker", "all two thousand"), r_pass, hold=4.0)
note(cue("docker", "the ten hidden") + 0.4, bx - 150, by + 2.2 * T_LH, "10 hidden tests fail at base", hold=3.6)
note(cue("docker", "all two thousand") + 0.4, bx + 300, by + 3.7 * T_LH, "2,434 + 10 pass with the patch", hold=3.0, rot=-1)
zoom(cue("docker", "Those outcomes"), 960, 540, 1.0)
rest = log_keep.index("[3/4] Harbor validation matrix (lint, nop=0.0, oracle=1.0)")
term_print(cue("docker", "Those outcomes") + 0.2, log_keep[oc + 3:rest], gap=0.1, cls_fn=log_cls)
t = t_end + 0.4

# ---------------------------------------------------------------- 10 harbor
t_end = voice("harbor", t + 0.2)
hids, th = term_print(t, log_keep[rest:rest + 7], gap=0.22, cls_fn=log_cls)
hx, hy = term_row_xy(hids[log_keep[rest + 2]])
zoom(t + 0.3, hx + 200, hy, 1.45)
term_mark(t + 1.3, hids[log_keep[rest + 2]], hold=2.2)
term_new(cue("harbor", "A separate verifier") - 0.9)
zoom(cue("harbor", "A separate verifier") - 0.9, 620, 300, 1.25)
te = term_type(cue("harbor", "A separate verifier") - 0.8, "cat evidence/jobs/option-conflicts-with__oracle/job.log")
jids, _ = term_print(te, oracle_log, gap=0.06)
hook_line = next(l for l in oracle_log if l.startswith("Running collect hook"))
term_mark(cue("harbor", "applies the agent"), jids[hook_line], hold=3.0)
te = term_type(cue("harbor", "The empty patch") - 1.4, "cat evidence/jobs/option-conflicts-with__nop/*/verifier/reward.txt")
nid_, _ = term_print(te, [nop_reward], cls_fn=lambda s: "fl")
te = term_type(cue("harbor", "The reference scores") - 1.0, "cat evidence/jobs/option-conflicts-with__oracle/*/verifier/reward.txt")
oid_, _ = term_print(te, [oracle_reward], cls_fn=lambda s: "ok")
term_mark(cue("harbor", "The empty patch") + 0.3, nid_[nop_reward], hold=3.5)
term_mark(cue("harbor", "The reference scores") + 0.3, oid_[oracle_reward], hold=3.0)
ox, oy = term_row_xy(oid_[oracle_reward])
zoom(cue("harbor", "The empty patch") - 0.4, 560, oy - 30, 1.5)
note(cue("harbor", "Break a single"), 330, oy + 40, "one broken pass→pass test = reward 0", hold=3.4, rot=-1.5)
zoom(t_end - 0.4, 960, 540, 1.0)
t = t_end + 0.5

# ---------------------------------------------------------------- 11 prover
t1 = open_from_taskbar(t, "edit")
show_doc(t1, "proof", "evidence › proof › option-conflicts-with.json", top_line=1)
t_end = voice("prover", t1 + 0.3)
l_mut = find(proof, '"mutants": 27')
x, y = row_xy(l_mut)
zoom(cue("prover", "Twenty seven") - 0.4, x + 300, y, 1.45)
mark(cue("prover", "Twenty seven"), l_mut, 2, hold=4.2)
l_neg = find(proof, '"operator": "negate-comparison"')
scroll_doc(cue("prover", "flipped") - 0.3, l_neg - 6)
x, y = row_xy(l_neg)
zoom(cue("prover", "flipped") - 0.2, x + 300, y, 1.4)
mark(cue("prover", "flipped"), l_neg, 1, hold=3.0)
mark(cue("prover", "flipped") + 0.25, l_neg + 2, 1, hold=2.8)
l_ag = find(proof, '"agents"')
l_part = find(proof, '"partial"', l_ag)
l_sab = find(proof, '"saboteur"', l_ag)
top = min(l_part, l_sab) - 3
scroll_doc(cue("prover", "Half a solution") - 0.6, top)
xp, yp = row_xy(l_part)
zoom(cue("prover", "Half a solution") - 0.4, xp + 260, yp + 60, 1.3)
mark(cue("prover", "partial credit"), l_part + 1, 1, hold=3.2)
mark(cue("prover", "A saboteur"), l_sab + 1, 1, hold=2.8)
t = t_end + 0.5

# ---------------------------------------------------------------- 12 five
t1 = open_from_taskbar(t, "brow")
show_page(t1 - 0.2, "report", 0)
zoom(t1 - 0.3, 960, 540, 1.0, dur=0.4)
t_end = voice("five", t1 + 0.4)
S = REPORT_SCALE
TABLE_Y = 1215 * S
scroll_page(cue("five", "five tasks") - 0.3, TABLE_Y - 40)
vy = BROW["y"] + B_TOP
view_top = (TABLE_Y - 40) / S                       # image px at the top of the view
ry = lambda img_y: vy + (img_y - view_top) * S          # noqa: E731
box(cue("five", "each on a different"), BROW["x"] + 72 * S, ry(1330), 1360 * S, 470 * S, hold=5.4)
zoom(cue("five", "a byte size"), 960, vy + 240, 1.25)
box(cue("five", "All five pass"), BROW["x"] + 1265 * S, ry(1240), 170 * S, 560 * S, hold=2.5)
t = t_end + 0.3

# ---------------------------------------------------------------- 13 numbers
t_end = voice("numbers", t + 0.3)
STATS_Y = 470 * S
scroll_page(t, STATS_Y - 40, dur=0.8)
band_y = vy + ((556 + 783) / 2 - (STATS_Y - 40) / S) * S
zoom(t + 0.2, BROW["x"] + 420 * S, band_y, 1.5, dur=1.0)
zoom(cue("numbers", "twelve thousand") - 0.2, BROW["x"] + 640 * S, band_y, 1.5, dur=0.8)
zoom(cue("numbers", "perfect Harbor") - 0.2, BROW["x"] + 930 * S, band_y, 1.5, dur=0.8)
zoom(t_end + 0.1, 960, 540, 1.0, dur=0.8)
t = t_end + 0.6

# ---------------------------------------------------------------- 14 rerun
t1 = open_from_taskbar(t, "edit")
l_disc = find(readme, "**Mock model disclosure.**")
show_doc(t1, "readme", "README.md", top_line=max(1, l_disc - 8))
t_end = voice("rerun", t1 + 0.3)
move(t1 + 0.6, 1100, 420, 1.3)
x, y = row_xy(l_disc)
zoom(cue("rerun", "The submitted run") - 0.4, x + 470, y + 70, 1.35)
mark(cue("rerun", "disclosed"), l_disc, 4, hold=4.2)
mark(cue("rerun", "Add a free"), l_disc + 4, 1, hold=3.2)
t = t_end + 0.5

# ---------------------------------------------------------------- 15 end
t1 = open_from_taskbar(t, "brow")
show_page(t1 - 0.2, "deck12")
zoom(t1 - 0.3, 960, 540, 1.0, dur=0.5)
t_end = voice("end", t1 + 0.6)
js.append(f'tl.to("#cam",{{scale:1.08,x:-77,y:-43,duration:{VO["end"] + 0.4:.2f},ease:"sine.inOut"}},{at(t1)});')
js.append(f'tl.to("#cam",{{scale:0.9,x:96,y:54,duration:1.2,ease:"power3.inOut"}},{at(t_end - 0.8)});')
js.append(f'tl.fromTo("#endcard",{{opacity:0}},{{opacity:1,duration:0.7,ease:"power2.inOut"}},{at(t_end - 0.2)});')
js.append(f'tl.fromTo("#end-mark",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:1.1,ease:"power1.inOut"}},{at(t_end + 0.3)});')
js.append(f'tl.fromTo("#end-line",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.5,ease:"power2.out"}},{at(t_end + 1.2)});')
js.append(f'tl.fromTo("#end-cmd",{{opacity:0}},{{opacity:1,duration:0.4}},{at(t_end + 1.7)});')
sfx(t_end - 0.85, "whoosh", 0.35)
TOTAL = round(t_end + 4.2, 2)

# ================================================================== HTML
sidebar = """<div class="side"><div class="side-h">EXPLORER</div>
<div class="tree-row dir">▾ proving-ground</div>
<div class="tree-row dir" style="padding-left:28px">▸ docs</div>
<div class="tree-row dir" style="padding-left:28px">▾ evidence</div>
<div id="tree-summary" class="tree-row" style="position:relative;padding-left:48px"><span id="trhl-summary" class="tree-hl"></span><span class="tl">run_summary.json</span></div>
<div id="tree-proof" class="tree-row" style="position:relative;padding-left:48px"><span id="trhl-proof" class="tree-hl"></span><span class="tl">proof/option-conflicts-with.json</span></div>
<div class="tree-row dir" style="padding-left:28px">▸ pg</div>
<div class="tree-row dir" style="padding-left:28px">▾ tasks/option-conflicts-with</div>
<div id="tree-instr" class="tree-row" style="position:relative;padding-left:48px"><span id="trhl-instr" class="tree-hl"></span><span class="tl">instruction.md</span></div>
<div class="tree-row" style="padding-left:48px">task.toml</div>
<div class="tree-row dir" style="padding-left:48px">▾ solution</div>
<div id="tree-patch" class="tree-row" style="position:relative;padding-left:68px"><span id="trhl-patch" class="tree-hl"></span><span class="tl">solution.patch</span></div>
<div class="tree-row dir" style="padding-left:48px">▾ tests/feature</div>
<div id="tree-tests" class="tree-row" style="position:relative;padding-left:68px"><span id="trhl-tests" class="tree-hl"></span><span class="tl">test_pg_option_conflicts_with.py</span></div>
<div class="tree-row dir" style="padding-left:28px">▸ workspace/click</div>
<div id="tree-changes" class="tree-row" style="position:relative;padding-left:48px"><span id="trhl-changes" class="tree-hl"></span><span class="tl">CHANGES.md</span></div>
<div id="tree-readme" class="tree-row" style="position:relative;padding-left:28px"><span id="trhl-readme" class="tree-hl"></span><span class="tl">README.md</span></div>
</div>"""

term_blocks.append((term["block"], term["html"]))
term_html = "".join(f'<div id="{b}" class="tblock">{"".join(h)}</div>' for b, h in term_blocks)

win = lambda d: f'left:{d["x"]}px;top:{d["y"]}px;width:{d["w"]}px;height:{d["h"]}px'  # noqa: E731
page_imgs = "".join(f'<img id="pg-{k}" class="page" src="{v}" alt="">' for k, v in pages.items())

CSS = f"""
@font-face{{font-family:"Caveat";src:url("assets/fonts/caveat.ttf") format("truetype");font-weight:400 700}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1920px;height:1080px;overflow:hidden;background:#EFE8DA}}
#root{{position:relative;width:1920px;height:1080px;overflow:hidden;font-family:"Nunito",sans-serif;color:#2B2838;background:#EFE8DA}}
#cam{{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0}}
.wall{{position:absolute;inset:0;background:#EFE8DA;background-image:radial-gradient(circle,rgba(43,40,56,.11) 1.3px,transparent 1.9px);background-size:26px 26px}}
.win{{position:absolute;border-radius:12px;overflow:hidden;border:1px solid rgba(43,40,56,.18);box-shadow:0 24px 60px rgba(43,40,56,.22),0 2px 6px rgba(43,40,56,.12)}}
.bar{{height:{TITLE_H}px;display:flex;align-items:center;gap:12px;padding:0 18px;font:700 16px "Nunito";}}
.dots i{{display:inline-block;width:13px;height:13px;border-radius:50%;margin-right:7px;background:#EBC0C9}}
.dots i:nth-child(2){{background:#EDCB8A}}.dots i:nth-child(3){{background:#BBD2AE}}
/* terminal */
#term{{background:#1E2440}} #term .bar{{background:#171C33;color:#C9C3DD}}
.tbody{{position:absolute;left:{T_PAD}px;top:{TITLE_H + T_PAD}px;right:{T_PAD}px;bottom:{T_PAD}px;overflow:hidden}}
.tblock{{position:absolute;left:0;top:0;width:100%;opacity:0}}
.trow{{position:absolute;left:0;height:{T_LH}px;width:100%;opacity:0;font:400 {T_FS}px/{T_LH}px "JetBrains Mono";color:#E7F2DF;white-space:pre}}
.trow.ok{{color:#BBD2AE}} .trow.fl{{color:#EBC0C9}} .trow.hd{{color:#C9BCE6;font-weight:700}}
.tmark{{position:absolute;left:-8px;right:-8px;top:2px;bottom:2px;background:rgba(237,203,138,.24);border-left:4px solid #EDCB8A;transform-origin:left;transform:scaleX(0);opacity:0}}
.ttxt{{position:relative}}
.pr{{color:#EDCB8A}} .ch{{opacity:0}} .caret{{display:inline-block;width:12px;height:24px;background:#E7F2DF;vertical-align:-4px;margin-left:2px}}
/* editor */
#edit{{background:#FFFDF8}} #edit .bar{{background:#EFE8DA;color:#4B4658;border-bottom:1px solid #E3DACB}}
.side{{position:absolute;left:0;top:{TITLE_H}px;bottom:0;width:{SIDEBAR}px;background:#F4EEE2;border-right:1px solid #E3DACB;padding:12px 0;font:600 16px/1 "Nunito";color:#4b4658}}
.side-h{{font-weight:900;font-size:13px;letter-spacing:.08em;color:#5F5A6B;padding:6px 18px 12px}}
.tree-row{{padding:7px 18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}} .tree-row.dir{{color:#55505F}}
.tree-hl{{position:absolute;inset:0;background:#E5DDF5;opacity:0}} .tl{{position:relative}}
.tabs{{position:absolute;left:{SIDEBAR}px;right:0;top:{TITLE_H}px;height:40px;background:#F4EEE2;border-bottom:1px solid #E3DACB}}
.tab{{position:absolute;opacity:0;left:0;top:0;height:40px;padding:0 22px;background:#FFFDF8;border-right:1px solid #E3DACB;border-top:2px solid #6F5DA8;font:700 16px/38px "Nunito"}}
.crumb{{position:absolute;opacity:0;left:{SIDEBAR + 22}px;top:{TITLE_H + 46}px;font:600 15px "Nunito";color:#5F5A6B}}
.doc{{position:absolute;left:{SIDEBAR}px;right:0;top:{E_TOP}px;bottom:0;overflow:hidden;opacity:0}}
.doc-in{{position:absolute;left:0;top:0;right:0}}
.row{{position:absolute;left:0;right:0;height:{E_LH}px;font:400 {E_FS}px/{E_LH}px "JetBrains Mono";white-space:pre;color:#2B2838}}
.gut{{display:inline-block;width:{GUTTER}px;text-align:right;padding-right:22px;color:#736C5E}}
.mark{{position:absolute;left:{GUTTER + 8}px;right:24px;top:{int(E_LH * .42)}px;height:{int(E_LH * .5)}px;background:#EDCB8A;border-radius:3px;transform-origin:left;transform:scaleX(0);opacity:0}}
.code{{position:relative}}
.md-h{{font-weight:800;color:#2B2838}} .md-b{{font-weight:800;color:#6F5DA8}} .md-c{{color:#4A6F96}}
.py-k{{color:#6F5DA8;font-weight:700}} .py-s{{color:#557A55}} .py-c{{color:#6E6878;font-style:italic}} .py-d{{color:#9A5B2E}}
.js-k{{color:#4A6F96}} .js-s{{color:#557A55}} .js-n{{color:#B4473A}}
.df-a{{color:#2F6B2F;background:#E5EEDD}} .df-r{{color:#B4473A;background:#F8E5E9}} .df-h{{color:#6F5DA8}} .df-m{{color:#6E6878}}
/* browser */
#brow{{background:#FFFDF8;opacity:0}}
#brow .bar{{background:#E7DFD0;color:#2B2838}}
.btabs{{position:relative;height:44px;width:380px}} .btab{{position:absolute;left:0;top:0;opacity:0;background:#FFFDF8;border-radius:10px 10px 0 0;height:36px;margin-top:8px;padding:0 20px;font:700 15px/36px "Nunito";min-width:300px}}
.tool{{position:absolute;left:0;right:0;top:{TITLE_H}px;height:50px;background:#FFFDF8;border-bottom:1px solid #E3DACB;display:flex;align-items:center;gap:14px;padding:0 18px;color:#5F5A6B;font:700 18px "Nunito"}}
.urls{{flex:1;position:relative;height:34px}} .url{{position:absolute;inset:0;opacity:0;height:34px;border-radius:17px;background:#F1EBDF;padding:0 18px;font:600 16px/34px "Nunito";color:#4b4658}}
.view{{position:absolute;left:0;right:0;top:{B_TOP}px;bottom:0;overflow:hidden;background:#fff}}
.page{{position:absolute;left:0;top:0;width:100%;opacity:0}}
/* taskbar */
.taskbar{{position:absolute;left:0;right:0;bottom:0;height:52px;background:#F7F2E8;border-top:1px solid #D8CFBF;display:flex;align-items:center;justify-content:center;gap:24px}}
.tb-ic{{width:46px;height:46px;border-radius:10px;display:grid;place-items:center;position:relative}}
.tb-on{{position:absolute;inset:0;border-radius:10px;background:#E8E0D2;opacity:0;border-bottom:3px solid #6F5DA8}}
.tb-g{{position:relative;width:30px;height:30px;border-radius:7px;display:grid;place-items:center;font:800 13px "JetBrains Mono"}}
.clock{{position:absolute;right:22px;font:700 14px "Nunito";color:#4b4658;text-align:right;line-height:1.3}}
/* cursor, notes, overlays */
#cursor{{position:absolute;left:0;top:0;width:30px;height:30px;z-index:900}}
#cursor-a{{transform-origin:2px 2px}}
#ring{{position:absolute;left:0;top:0;width:44px;height:44px;border-radius:50%;border:3px solid #6F5DA8;opacity:0;z-index:899}}
.note{{position:absolute;z-index:800;font:700 40px/1.05 "Caveat";color:#6F5DA8;white-space:nowrap;clip-path:inset(0 100% 0 0);
  background:rgba(255,253,248,.92);padding:2px 14px 6px;border-radius:10px}}
.hbox{{position:absolute;z-index:700;background:rgba(237,203,138,.28);border:3px solid #EDCB8A;border-radius:10px;transform-origin:left;transform:scaleX(0)}}
/* end card */
#endcard{{position:absolute;inset:0;z-index:2000;background:#F7F2E8;background-image:radial-gradient(circle,rgba(43,40,56,.10) 1.3px,transparent 1.9px);background-size:26px 26px;opacity:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px}}
#end-mark{{font:700 190px/1.1 "Caveat";color:#2B2838;clip-path:inset(0 100% 0 0);padding:0 40px}}
#end-line{{font:800 44px "Nunito";color:#2B2838}}
#end-line b{{background:linear-gradient(to bottom,transparent 56%,#BBD2AE 56%,#BBD2AE 95%,transparent 95%);padding:0 4px}}
#end-cmd{{font:500 30px "JetBrains Mono";color:#4b4658;background:#EFE8DA;border:2px solid #2B2838;border-radius:12px;padding:10px 24px;margin-top:20px}}
"""

CURSOR_SVG = ('<svg id="cursor" viewBox="0 0 30 30"><g id="cursor-a"><path d="M3 2 L3 24 L9 18.5 L13 27 L17 25.2 L13 17 L21 17 Z" '
              'fill="#fff" stroke="#2B2838" stroke-width="1.6" stroke-linejoin="round"/></g></svg>')

body = f"""
<div id="cam" data-layout-allow-overflow data-layout-allow-overlap>
  <div class="wall"></div>
  <div id="term" class="win" data-layout-allow-overlap data-layout-allow-occlusion style="{win(TERM)};z-index:10">
    <div class="bar"><span class="dots"><i></i><i></i><i></i></span><span>Terminal · ~/proving-ground</span></div>
    <div class="tbody">{term_html}</div>
  </div>
  <div id="edit" class="win" data-layout-allow-overlap data-layout-allow-occlusion style="{win(EDIT)};z-index:9">
    <div class="bar"><span class="dots"><i></i><i></i><i></i></span><span>proving-ground · Code</span></div>
    {sidebar}
    <div class="tabs">{''.join(f'<div class="tab" id="tab-{k}">{e(d["label"].split("/")[-1])}</div>' for k, d in docs.items())}</div>
    {''.join(f'<div class="crumb" id="crumb-{k}">{e(c)}</div>' for k, c in crumbs.items())}
    {''.join(docs_html)}
  </div>
  <div id="brow" class="win" data-layout-allow-overlap data-layout-allow-occlusion style="{win(BROW)};z-index:8">
    <div class="bar"><span class="dots"><i></i><i></i><i></i></span><div class="btabs">{''.join(f'<div class="btab" id="btab-{k}">{e(v)}</div>' for k, v in TABT.items())}</div></div>
    <div class="tool"><span>←</span><span>→</span><span>⟳</span><div class="urls">{''.join(f'<div class="url" id="url-{k}">{e(v)}</div>' for k, v in URL.items())}</div></div>
    <div class="view">{page_imgs}</div>
  </div>
  {''.join(els)}
  <div class="taskbar">
    <div class="tb-ic" id="tb-term"><i class="tb-on" id="tbon-term"></i><span class="tb-g" style="background:#1E2440;color:#EDCB8A">&gt;_</span></div>
    <div class="tb-ic" id="tb-edit"><i class="tb-on" id="tbon-edit"></i><span class="tb-g" style="background:#6F5DA8;color:#fff">{{ }}</span></div>
    <div class="tb-ic" id="tb-brow"><i class="tb-on" id="tbon-brow"></i><span class="tb-g" style="background:#4A6F96;color:#fff">◎</span></div>
    <div class="clock">18:42<br>05-12-2026</div>
  </div>
  <div id="ring"></div>
  {CURSOR_SVG}
</div>
<div id="endcard" data-hold>
  <div id="end-mark">Proving Ground</div>
  <div id="end-line">a task factory that only ships tasks it can <b>prove</b></div>
  <div id="end-cmd">python pg/run.py --llm mock</div>
</div>
"""

page = f"""<!doctype html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=1920, height=1080">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{CSS}</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
{body}
{''.join(audio)}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
tl.set("#cursor",{{x:{1500},y:{700}}},0);
{chr(10).join(js)}
tl.set({{}},{{}},{TOTAL});
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body></html>
"""
(HERE / "index.html").write_text(page, encoding="utf-8")
print(f"index.html: {TOTAL}s, {len(js)} timeline statements, {len(audio)} audio clips")
for k, v in VSTART.items():
    print(f"  {k:12s} voice @ {v:6.2f}s  ({VO[k]:.1f}s)")
