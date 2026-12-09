#!/usr/bin/env python3
"""l3-plan-render: contract-format markdown -> one self-contained HTML page.

Usage:
  render.py X.md                   build: check, then write X.html beside it (plan.md -> index.html)
  render.py check X.md             lint only; exit 1 on any ERROR
  render.py components [--write]   the component table from the registry (--write: docs/COMPONENTS_AVAILABLE.md)

Every rendered block carries data-md="a-b" (1-based plan.md lines) so comments can point
back at the source. Answers, challenge replies and comments live in X.state.json
(plan.md -> plan.state.json), written by serve.py. Syntax: ../CONTRACT.md.
Stdlib + vendored markdown-it-py.
"""
import argparse
import difflib
import hashlib
import html
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(HERE / "_vendor"))
from markdown_it import MarkdownIt  # noqa: E402

ASSETS = SKILL / "assets"
COMPONENTS_DOC = ROOT / "docs/COMPONENTS_AVAILABLE.md"

FRONT_KEYS = {"title", "contract", "type", "eyebrow", "h1", "summary", "chips", "tabs", "doc", "skill", "status"}
TAB_IDS = {"plan": "plan", "open questions": "questions", "questions": "questions", "testing": "testing",
           "challenging the design": "challenges", "challenges": "challenges", "agent progress": "agents"}
CALLOUTS = {"bug": "Bug", "ok": "OK", "note": "Note", "warn": "Watch out"}
PLACEHOLDER = "TODO(plan)"
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600'
         '&family=IBM+Plex+Sans+Condensed:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">')

md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])


def esc(s):
    return html.escape(str(s), quote=True)


def inline(text):
    return md.renderInline(text or "").strip()


def markdown(text):
    return md.render(text or "")


def contract_version():
    m = re.search(r"^contract:\s*(\d+)", (SKILL / "CONTRACT.md").read_text(), flags=re.M)
    return int(m.group(1)) if m else None


def html_path(md_path):
    """plan.md -> index.html (a plan folder), anything else X.md -> X.html."""
    p = Path(md_path)
    return p.with_name("index.html") if p.name == "plan.md" else p.with_suffix(".html")


def state_path(md_path):
    return Path(md_path).with_suffix(".state.json")


def atomic_write(path, text):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod



# ---------- source ----------

def split_front(text):
    """(meta, meta_lines, body). The front matter is blanked, not cut, so token lines stay file lines."""
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    meta, where = {}, {}
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for n in range(1, i):
                    m = re.match(r"^([A-Za-z_][\w-]*):\s?(.*)$", lines[n])
                    if m:
                        meta[m.group(1)] = re.sub(r"\s+#\s.*$", "", m.group(2)).strip()
                        where[m.group(1)] = n + 1
                lines[:i + 1] = [""] * (i + 1)
                break
    return meta, where, lines


HEAD_ATTRS = re.compile(r"^(.*?)\s*\{((?:[#.][^\s{}]+\s*)+)\}\s*$")


def strip_heading_attrs(lines):
    """`## 03 Title {#p-03 .open}` -> attrs keyed by the heading's 1-based first line; the braces go.
    Heading lines come from markdown-it itself, so fences, indents and setext match the render."""
    attrs = {}
    for t in md.parse("\n".join(lines)):
        if t.type != "heading_open" or not t.map:
            continue
        i = t.map[0] if t.markup.startswith("#") else t.map[1] - 2      # setext: last text line
        m = HEAD_ATTRS.match(lines[i])
        if m and m.group(1).strip().strip("#").strip():
            parts = m.group(2).split()
            attrs[t.map[0] + 1] = {"id": next((x[1:] for x in parts if x.startswith("#")), None),
                                   "classes": [x[1:] for x in parts if x.startswith(".")]}
            lines[i] = m.group(1)
    return attrs


def blocks_of(tokens):
    out, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t.nesting == 1:
            close, j = t.type[:-5] + "_close", i + 1
            while not (tokens[j].type == close and tokens[j].level == t.level):
                j += 1
            out.append(tokens[i:j + 1])
            i = j + 1
        else:
            out.append([t])
            i += 1
    return out


def rng(tok):
    return f"{tok.map[0] + 1}-{tok.map[1]}"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def heading_text(block):
    return "".join(c.content for c in (block[1].children or []) if c.type in ("text", "code_inline")).strip()


# ---------- page context ----------

class Page:
    def __init__(self, path, text):
        self.path = Path(path)
        self.meta, self.meta_lines, lines = split_front(text)
        self.attrs = strip_heading_attrs(lines)
        self.lines = lines
        self.tokens = md.parse("\n".join(lines))
        for t in self.tokens:
            if t.map and t.nesting == 1:
                t.attrSet("data-md", rng(t))
        self.errors, self.warns = [], []
        self.raw = text
        self.ids, self.qids, self.cids, self.spec_ids = set(), [], [], []
        self.used = set()                              # routed fence words this page rendered: their assets inline once
        self.deps = []                                 # files a component read (a linked html-block): serve.py watches them
        self.last = ""
        self.has = {"questions": None, "challenges": None}
        self.rows = None
        self.test_ids = set()                          # set while a testflow renders its step notes

    def err(self, line, msg):
        self.last = msg
        self.errors.append(f"{self.path.name}:{line}: {msg}" if line else msg)

    def warn(self, line, msg):
        self.warns.append(f"{self.path.name}:{line}: {msg}" if line else msg)

    def uid(self, want, line, explicit=True):
        base = want
        n = 2
        while want in self.ids:
            want = f"{base}-{n}"
            n += 1
        if want != base and explicit:
            self.err(line, f"duplicate id #{base}")
        self.ids.add(want)
        return want

    # ---------- engine API: all an L1 component may call (CONTRACT.md, Engine API) ----------

    def use(self, r, tok, args, cells=()):
        """Check, then render, a routed fence. A check that returns None, or a component that raises,
        renders a red callout: one bad fence never stops the build."""
        self.used.add(r.kind)
        n = len(self.errors)
        try:
            parsed = r.mod.check(self, tok, args)
            if parsed is not None:
                return r.mod.render(self, tok, parsed, cells)
        except Exception as e:                         # a component bug, reported like any bad fence
            self.err(tok.map[0] + 1, f"{r.kind}: component crashed: {type(e).__name__}: {e}")
        if len(self.errors) == n:
            self.err(tok.map[0] + 1, f"{r.kind}: check failed")
        out = self.bad(tok, f"Bad {r.kind}", self.last)
        if cells:                                      # the ### notes still show, as plain blocks
            out += "\n" + render_blocks(self, [b for _, h, body in cells for b in (h, *body)])
        return out

    def json(self, tok):
        """The fence body as a JSON object, or None after an error."""
        kind, line = fence_kind(tok), tok.map[0] + 1
        try:
            spec = json.loads(tok.content)
        except ValueError as e:
            self.err(line, f"{kind} fence is not valid JSON: {e}")
            return None
        if not isinstance(spec, dict):
            self.err(line, f"{kind} spec must be a JSON object")
            return None
        return spec

    def bad(self, tok, title, msg):
        return f'<div class="callout bug" data-md="{rng(tok)}"><h3>{esc(title)}</h3><p>{esc(msg)}</p></div>'

    def figure(self, kind, tok, figs, caption="", dotted=False):
        """The .fig wrapper around drawn figures; nodes and edges point at their spec lines, the caption at its own."""
        body = tag_figure(self, tok, figs, dotted)
        src, first = fence_lines(tok), tok.map[0] + 2
        cap_line = next((first + i for i, ln in enumerate(src) if '"caption"' in ln), tok.map[0] + 1)
        cap = f'<p class="cap" data-md="{cap_line}-{cap_line}">{inline(caption)}</p>' if caption else ""
        return f'<div class="fig fig-{kind}" data-md="{rng(tok)}">\n{body}\n{cap}</div>'

    def tag_figure(self, tok, figs, dotted=False):
        return tag_figure(self, tok, figs, dotted)

    def side_notes(self, where, fid, nodes, cells, hint):
        return step_notes(self, where, fid, nodes, cells, hint)

    def node_data(self, nodes):
        return node_data(nodes)

    def keyed(self, tok):
        return parse_keyed(tok)

    def blocks(self, blocks):
        return render_blocks(self, blocks)

    def table_rows(self):
        return table_rows(self)

    def component(self, word):
        return ROUTES[word].mod


# ---------- fence renderers ----------

def fence_lines(tok):
    body = tok.content[:-1] if tok.content.endswith("\n") else tok.content
    return body.split("\n") if body else []


# ---------- syntax colour ----------
# Line by line at build time, so every line keeps its own data-md span (comments and diff marks
# hang off it); a library that re-renders the whole <code> would drop them. Only a block comment
# or a backtick string carries over to the next line.

HL_KW = {
    "go": "break case chan const continue default defer else fallthrough for func go goto if import interface map package range return select struct switch type var nil true false iota",
    "ts": "abstract as async await break case catch class const continue default delete do else enum export extends false finally for from function if implements import in instanceof interface let new null of private protected public readonly return static super switch this throw true try type typeof undefined var void while yield",
    "py": "and as assert async await break class continue def del elif else except False finally for from global if import in is lambda None nonlocal not or pass raise return True try while with yield",
    "sql": "select from where and or not insert into values update set delete create alter drop table index on join left right inner outer group by order having limit as null is in exists case when then else end primary key default",
    "sh": "if then else elif fi for while do done case esac function in export local return",
    "json": "true false null",
    "yaml": "true false null",
}
HL_ALIAS = {"golang": "go", "js": "ts", "javascript": "ts", "typescript": "ts", "tsx": "ts", "jsx": "ts", "mjs": "ts",
            "python": "py", "bash": "sh", "shell": "sh", "zsh": "sh", "console": "sh", "yml": "yaml", "postgres": "sql"}
HL_TYPES = {"go": set("any bool byte error float32 float64 int int32 int64 rune string uint uint32 uint64".split()),
            "ts": set("any boolean never number object string unknown void".split())}
HL_LINE_COMMENT = {"go": "//", "ts": "//", "py": "#", "sql": "--", "sh": "#", "yaml": "#"}
HL_TOKEN = re.compile(r"""(?P<str>"(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?)|(?P<num>\b\d[\w.]*)|(?P<id>[A-Za-z_$][\w$]*)""")


def hl_lang(lang):
    lang = lang[7:] if lang.startswith("pseudo-") else lang
    lang = HL_ALIAS.get(lang.lower(), lang.lower())
    return lang if lang in HL_KW else None


def highlight(lang, line, state):
    """One line as HTML with tk-* spans; `state` carries an open /* comment or backtick string."""
    out, i, n = [], 0, len(line)
    kws = set(HL_KW[lang].split())
    if lang == "sql":
        kws |= {k.upper() for k in kws}

    def span(cls, text):
        if text:
            out.append(f'<span class="tk-{cls}">{esc(text)}</span>')
    while i < n:
        if state.get("open") == "*/":
            j = line.find("*/", i)
            span("com", line[i:n if j < 0 else j + 2])
            state["open"] = "*/" if j < 0 else None
            i = n if j < 0 else j + 2
            continue
        if state.get("open") == "`":
            j = line.find("`", i)
            span("str", line[i:n if j < 0 else j + 1])
            state["open"] = "`" if j < 0 else None
            i = n if j < 0 else j + 1
            continue
        rest = line[i:]
        lc = HL_LINE_COMMENT.get(lang)
        if lc and rest.startswith(lc):
            span("com", rest)
            break
        if lang in ("go", "ts") and rest.startswith("/*"):
            state["open"] = "*/"
            span("com", "/*")
            i += 2
            continue
        if lang in ("go", "ts", "sh") and rest.startswith("`"):
            state["open"] = "`"
            span("str", "`")
            i += 1
            continue
        m = HL_TOKEN.match(line, i)
        if not m:
            out.append(esc(line[i]))
            i += 1
            continue
        text, after = m.group(0), line[m.end():].lstrip()
        if m.group("str"):
            span("key" if lang in ("json", "yaml") and after.startswith(":") else "str", text)
        elif m.group("num"):
            span("num", text)
        elif text in kws:
            span("kw", text)
        elif lang == "yaml" and after.startswith(":") and not line[:i].strip(" -"):
            span("key", text)
        elif after.startswith("("):
            span("fn", text)
        elif text in HL_TYPES.get(lang, ()) or (lang in ("go", "ts") and text[0].isupper()):
            span("ty", text)
        else:
            out.append(esc(text))
        i = m.end()
    return "".join(out)


def code_lines(tok, marks=None, lang=None):
    first = tok.map[0] + 2
    out, state = [], {}
    for i, ln in enumerate(fence_lines(tok)):
        cls = "ln" + (f" {marks[i]}" if marks and i in marks else "")
        body = highlight(lang, ln, state) if lang else esc(ln)
        out.append(f'<span class="{cls}" data-md="{first + i}-{first + i}">{body}</span>')
    return "".join(out)


def parse_code_info(info):
    parts = info.split()
    lang = parts[0] if parts else ""
    flags = [p for p in parts[1:] if p in ("before", "after", "bug")]
    loc = " ".join(p for p in parts[1:] if p not in ("before", "after", "bug"))
    return lang, loc, flags


def code(page, tok, marks=None, role=None):
    lang, loc, flags = parse_code_info(tok.info)
    test = next((w for w in loc.split() if w in page.test_ids), None)   # a testflow test's own code
    if test:
        loc = " ".join(w for w in loc.split() if w != test)
    pseudo = lang.startswith("pseudo-")
    tags = [f'<span class="tag tag-test">{esc(test)}</span>'] if test else []
    if pseudo:
        tags.append(f'<span class="tag tag-pseudo">pseudo · {esc(lang[7:])}</span>')
    if role:
        tags.append(f'<span class="tag tag-{role}">{"today" if role == "before" else "proposed"}</span>')
    head = ""
    if loc or tags:
        head = f'<div class="loc">{esc(loc)}{"".join(tags)}</div>'
    cls = "code-block" + (" pseudo" if pseudo else "") + (" bug" if "bug" in flags else "")
    lang_cls = f' class="language-{esc(lang[7:] if pseudo else lang)}"' if lang else ""
    attr = f' data-test="{esc(test)}"' if test else ""
    return (f'<div class="{cls}"{attr} data-md="{rng(tok)}">{head}'
            f'<pre><code{lang_cls}>{code_lines(tok, marks, hl_lang(lang))}</code></pre></div>')


def code_pair(page, before, after):
    a, b = fence_lines(before), fence_lines(after)
    bug = "bug" in parse_code_info(before.info)[2]
    mb, ma = {}, {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            for i in range(i1, i2):
                mb[i] = "ln-bug" if bug else "ln-focus"
        if op in ("replace", "insert"):
            for j in range(j1, j2):
                ma[j] = "ln-add"
    return (f'<div class="pair" data-md="{before.map[0] + 1}-{after.map[1]}">'
            f'{code(page, before, mb, "before")}{code(page, after, ma, "after")}</div>')



def tag_figure(page, tok, figs, dotted=False):
    """Join the l1 figures and point every node and edge at its line in the spec fence `tok`.
    dotted: a node id `table.col` is a column, found on the lines after its table's."""
    line = tok.map[0] + 1
    src = fence_lines(tok)
    first = tok.map[0] + 2

    def find(pattern):
        for i, ln in enumerate(src):
            if re.search(pattern, ln):
                return first + i
        return None

    def node_line(nid):
        if "." in nid and dotted:
            t, c = nid.split(".", 1)
            start = node_line(t)
            if start:
                for i in range(start - first, len(src)):
                    if re.search(rf'"{re.escape(c)}"', src[i]):
                        return first + i
        q = re.escape(json.dumps(nid)[1:-1])
        return find(rf'"id"\s*:\s*"{q}"') or find(rf'"name"\s*:\s*"{q}"') or line

    def tag_node(m):
        nid = html.unescape(m.group(1))
        n = node_line(nid)
        return f'{m.group(0)} data-md="{n}-{n}"'

    def tag_edge(m):
        a, b = html.unescape(m.group(1)).split(">", 1)
        n = find(rf'"from"\s*:\s*"{re.escape(a)}".*"to"\s*:\s*"{re.escape(b)}"') or line
        return f'{m.group(0)} data-md="{n}-{n}"'

    body = "\n".join(figs)
    body = re.sub(r'data-node="([^"]*)"', tag_node, body)
    return re.sub(r'data-edge="([^"]*)"', tag_edge, body)



REL_MARK = re.compile(r"\s+([#>])$")


def table_relations(page):
    """Table relations: a header ending ` #` holds each row's key (the cell's first code span), one ending ` >` the keys
    the row links to (every code span). Strips the marks, stamps `data-key` / `data-links` (JSON) on body rows, and
    fails check on a duplicate key, a link to no key, or two `#` columns in one table. Runs before anything renders."""
    keys, links, marks, head, tr, col = {}, [], {}, False, None, 0
    for t in page.tokens:
        if t.type == "table_open":
            marks = {}
        elif t.type in ("thead_open", "thead_close"):
            head = t.type == "thead_open"
        elif t.type == "tr_open":
            tr, col, out = t, 0, []
        elif t.type == "inline" and tr is not None:
            m = REL_MARK.search(t.content) if head else None
            if m:
                if m.group(1) == "#" and "#" in marks.values():
                    page.err(tr.map[0] + 1, "table relations: two `#` columns in one table; a row has one key")
                marks[col] = m.group(1)
                t.content = t.content[:m.start()]
                if t.children and t.children[-1].type == "text":
                    t.children[-1].content = REL_MARK.sub("", t.children[-1].content)
            elif not head and col in marks:
                ids = [c.content for c in t.children or [] if c.type == "code_inline"]
                if marks[col] == "#" and ids:
                    if ids[0] in keys:
                        page.err(tr.map[0] + 1, f"table relations: key `{ids[0]}` is also declared on line {keys[ids[0]]}")
                    keys.setdefault(ids[0], tr.map[0] + 1)
                    tr.attrSet("data-key", ids[0])
                elif marks[col] == ">":
                    out += [i for i in dict.fromkeys(ids) if i not in out]
                    tr.attrSet("data-links", json.dumps(out, ensure_ascii=False, separators=(",", ":")))
                    links += [(tr.map[0] + 1, i) for i in ids]
            col += 1
        elif t.type == "tr_close":
            tr = None
    for line, key in links:
        if key not in keys:
            page.err(line, f"table relations: `{key}` links to no row; no `#` column declares it")


DIFF_CELL = re.compile(r"^([+~!-]) (?=\S)")
DIFF_CLASS = {"+": "d-new", "~": "d-changed", "-": "d-removed", "!": "d-bug"}


def table_diff_cells(page):
    """A body cell starting `+ `, `~ `, `- ` or `! ` takes the flow's new / changed / removed / bug colour.
    Stamps the class on its <td> and strips the marker and its space. Runs before anything renders."""
    head, td = False, None
    for t in page.tokens:
        if t.type in ("thead_open", "thead_close"):
            head = t.type == "thead_open"
        elif t.type == "td_open":
            td = t
        elif t.type == "inline" and td is not None:
            m = None if head else DIFF_CELL.match(t.content)
            if m:
                td.attrJoin("class", DIFF_CLASS[m.group(1)])
                t.content = t.content[2:]
                if t.children and t.children[0].type == "text":
                    t.children[0].content = t.children[0].content[2:]
            td = None


def table_rows(page):
    """{first cell's text: (line, [(header, cell html), ...])} over every GFM table on the page."""
    if page.rows is None:
        page.rows, head, cells, in_head, tr = {}, [], [], False, None
        for t in page.tokens:
            if t.type in ("thead_open", "thead_close"):
                in_head = t.type == "thead_open"
            elif t.type == "tr_open":
                cells, tr = [], t
            elif t.type == "inline" and tr is not None:
                cells.append(t.content)
            elif t.type == "tr_close":
                if in_head:
                    head = cells
                elif cells:
                    key = re.sub(r"[`*_]", "", cells[0]).strip()
                    if key and key not in page.rows:
                        page.rows[key] = (tr.map[0] + 1, [(h, inline(c)) for h, c in zip(head[1:], cells[1:])])
                tr = None
    return page.rows



def node_data(nodes):
    """{id: {name, sub: [..], shape}} for the viewer's step panel."""
    def subs(n):
        s = n.get("sub") or []
        return [s] if isinstance(s, str) else [str(x) for x in s]
    return {i: {"name": str(n.get("name", i)), "sub": subs(n), "shape": n.get("shape", "action")} for i, n in nodes.items()}


def h3_cells(blocks, j):
    """Each ### section from blocks[j] on, to the end of the run: [(heading text, heading block, body blocks)], next index."""
    cells = []
    while j < len(blocks) and blocks[j][0].type == "heading_open" and blocks[j][0].tag == "h3":
        k = j + 1
        while k < len(blocks) and not (blocks[k][0].type == "heading_open" and blocks[k][0].tag == "h3"):
            k += 1
        cells.append((heading_text(blocks[j]).strip("` "), blocks[j], blocks[j + 1:k]))
        j = k
    return cells, j


def step_notes(page, where, fid, nodes, cells, hint):
    """One .tf-cell per `### <node id>` section; a --- line splits it into before / after the step's tests."""
    notes, done = [], set()
    for nid, h, blocks in cells:
        hl = h[0].map[0] + 1
        if nid not in nodes:
            page.err(hl, f"{where}: ### {nid} is not a node of flow {fid}; {hint}")
        elif nid in done:
            page.err(hl, f"{where}: two cells for {nid}")
        done.add(nid)
        end = (blocks[-1][0] if blocks else h[0]).map[1]
        cut = next((k for k, b in enumerate(blocks) if b[0].type == "hr"), len(blocks))   # above --- = before the tests
        after = (f'\n{render_blocks(page, blocks[cut:cut + 1])}\n<div class="tf-cell-body tf-after">\n'
                 f'{render_blocks(page, blocks[cut + 1:])}\n</div>') if cut < len(blocks) else ""
        notes.append(f'<div class="tf-cell" data-cell="{esc(nid)}" data-md="{hl}-{end}">'
                     f'<h4 data-md="{rng(h[0])}">{esc((nodes.get(nid) or {}).get("name", nid))} <code>{esc(nid)}</code></h4>'
                     f'<div class="tf-cell-body tf-before">\n{render_blocks(page, blocks[:cut])}\n</div>{after}</div>')
    return notes



def parse_keyed(tok):
    """`key: value` lines, then `- ` option lines, then free text. Returns (keys, options, rest, lines)."""
    keys, opts, rest = {}, [], []
    first = tok.map[0] + 2
    last = None
    for i, ln in enumerate(fence_lines(tok)):
        m = re.match(r"^(title|context|placeholder):\s*(.*)$", ln)
        if m and not rest and not opts:
            keys[m.group(1)] = [m.group(2), first + i]
            last = m.group(1)
        elif ln.startswith("- ") and not rest:
            opts.append((ln[2:], first + i))
            last = None
        elif ln.strip() and last and not opts and not rest and ln.startswith("  "):
            keys[last][0] += " " + ln.strip()      # indented continuation of a key
        elif ln.strip() or rest:
            rest.append((ln, first + i))
            last = None
    return keys, opts, rest



# ---------- the registry ----------
# One row per markdown construct the engine renders itself. Routed fences (l1/route.py) bring their own
# COMPONENT rows, slotted in at ROUTED; `render.py components` prints the table.

ROUTED = {}
ENGINE_COMPONENTS = [
    {"name": "Header", "write": "front matter: `title`, `contract`, `type`, `eyebrow`, `h1`, `summary`, `chips` (`|`-separated, first highlighted), `tabs`",
     "renders": "page head + chips", "notes": "`title` and `contract` are required. Docs may add `doc`, `skill`, `status`."},
    {"name": "Tabs", "write": "`# Plan`, `# Open questions`, `# Testing`, `# Challenging the design` … (H1); order from front matter `tabs:`",
     "renders": "tab bar + one panel per H1", "notes": "`#<panel>` deep-links a tab. Tabs holding questions or challenges show an open-count badge. No H1 = one untabbed panel."},
    {"name": "Collapsible headers", "write": "`## 03 Title {#p-03}`; the first paragraph under it is the gist; `{.open}` starts it expanded",
     "renders": "`<details>` fold whose gist hides when open", "notes": "Every H2 folds. A leading two-digit number renders as the fold number. Each panel with folds gets an Expand all button; `#p-03` opens that fold."},
    ROUTED,
    {"name": "Code + locator", "write": "```` ```go path/x.go:212 ````", "renders": "locator line + code block, coloured by its language", "notes": "Real code, quoted from the file. Each line carries its own `data-md`. Colour is applied per line at build time for go, ts/js, py, json, sql, sh and yaml."},
    {"name": "Before / after pair", "write": "```` ```go path:212 before [bug] ```` immediately followed by ```` ```go path:212 after ````",
     "renders": "two blocks, changed lines auto-marked", "notes": "difflib marks the lines: after = green; before = red with `bug`, otherwise violet. A lone `before` fence is today's code with no marks."},
    {"name": "Pseudo-code", "write": "```` ```pseudo-go ```` (any `pseudo-<lang>`)", "renders": "code block tagged pseudo", "notes": "Logic that doesn't fit in a chart's boxes."},
    {"name": "Callouts", "write": "`> [!bug] Title`, `> [!ok]`, `> [!note]`, `> [!warn]`", "renders": "coloured callout box", "notes": "Prod errors, constraints."},
    {"name": "Check list", "write": "`- [ ] item` list items", "renders": "checkbox list", "notes": "Verify sections."},
    {"name": "Tables", "write": "GFM table; a header ending ` #` holds the row's key (first code span), one ending ` >` the keys it links to (every code span). A body cell starting `+ `, `~ `, `- ` or `! ` is a diff cell",
     "renders": "scrolling table; related rows are clickable; diff cells take the flow's colours: `+` new (blue), `~` changed (dashed blue), `-` removed (grey, struck), `!` bug (red)",
     "notes": "Test matrices, comparisons. Click a related row to light the rows it links to and the rows linking to it, within the tab. A link to no key fails check. A diff cell's marker and its space are stripped."},
    {"name": "Comments + copy to Claude", "write": "nothing", "renders": "select text or click a chart node → comment popover; open comments show as margin pins",
     "notes": "Saves to `comments` in the state file. Copy one or \"Copy all open\" gives `plan.md:42-47 (node x)` + quote + comment."},
]

# ---------- L1 components ----------
# l1/route.py maps each fence word to its component; the engine never names one. component.py files import the
# engine API (esc, inline, rng, fence_lines, markdown) from `plan_engine`, which is this module.

sys.modules["plan_engine"] = sys.modules[__name__]
route = load_module("pp_route", ROOT / "l1/route.py")
ROUTES = route.load_all()


def routed_rows():
    for r in ROUTES.values():
        c = r.mod.COMPONENT
        yield from (c if isinstance(c, list) else [c])


COMPONENTS = [row for c in ENGINE_COMPONENTS for row in (routed_rows() if c is ROUTED else [c])]

def fence_kind(tok):
    return (tok.info.split() or [""])[0]


def is_code(tok, role):
    return tok.type == "fence" and fence_kind(tok) not in ROUTES and role in parse_code_info(tok.info)[2]


def fence(page, tok, cells=()):
    kind, *args = tok.info.split() or [""]
    if kind in ROUTES:
        return page.use(ROUTES[kind], tok, args, cells)
    if is_code(tok, "after"):
        page.warn(tok.map[0] + 1, "an `after` fence with no `before` fence right above it renders unmarked")
    return code(page, tok)


# ---------- markdown blocks ----------

def callout(page, block):
    inner = block[1:-1]
    if len(inner) < 3 or inner[0].type != "paragraph_open":
        return None
    first = inner[1].content
    m = re.match(r"^\[!(\w+)\][ \t]*(.*)", first, flags=re.S)
    if not m or m.group(1).lower() not in CALLOUTS:
        return None
    kind = m.group(1).lower()
    title_line, _, rest = m.group(2).partition("\n")
    title = title_line or CALLOUTS[kind]
    body = f'<p>{inline(rest)}</p>' if rest.strip() else ""
    body += md.renderer.render(inner[3:], md.options, {})
    return (f'<div class="callout {kind}" data-md="{rng(block[0])}"><h3>{inline(title)}</h3>{body}</div>')


def check_list(block):
    items = [i for i, t in enumerate(block) if t.type == "list_item_open"]
    marks = []
    for i in items:
        inl = next((t for t in block[i:] if t.type == "inline"), None)
        if not inl or not re.match(r"^\[[ xX]\]\s", inl.content):
            return None
        marks.append(inl)
    for i, inl in zip(items, marks):
        txt = inl.children[0]
        if re.match(r"^\[[xX]\]", txt.content):
            block[i].attrJoin("class", "done")
        txt.content = re.sub(r"^\[[ xX]\]\s", "", txt.content)
    block[0].attrJoin("class", "check")
    return md.renderer.render(block, md.options, {})


def render_block(page, block):
    t = block[0]
    if t.type == "fence":
        return fence(page, t)
    if t.type == "code_block":
        return code(page, t)
    if t.type == "blockquote_open":
        return callout(page, block) or md.renderer.render(block, md.options, {})
    if t.type == "table_open":
        return f'<div class="scroll" data-md="{rng(t)}">{md.renderer.render(block, md.options, {})}</div>'
    if t.type == "bullet_list_open":
        return check_list(block) or md.renderer.render(block, md.options, {})
    if t.type == "hr":
        return f'<hr data-md="{rng(t)}">'
    return md.renderer.render(block, md.options, {})


def render_blocks(page, blocks):
    out, i = [], 0
    while i < len(blocks):
        t = blocks[i][0]
        if t.type == "fence" and is_code(t, "before") and i + 1 < len(blocks) and is_code(blocks[i + 1][0], "after"):
            out.append(code_pair(page, t, blocks[i + 1][0]))
            i += 2
            continue
        r = ROUTES.get(fence_kind(t)) if t.type == "fence" else None
        if r and r.notes:
            cells, j = h3_cells(blocks, i + 1)       # each ### after it, to the fold's end, is one node's notes
            out.append(fence(page, t, cells))
            i = j
            continue
        if r and r.group:
            j = i
            while j < len(blocks) and blocks[j][0].type == "fence" and fence_kind(blocks[j][0]) == r.kind:
                j += 1
            group = [b[0] for b in blocks[i:j]]
            inner = "\n".join(fence(page, g) for g in group)
            span = f'{group[0].map[0] + 1}-{group[-1].map[1]}'
            out.append(f'<div class="{r.group}" data-md="{span}">{inner}</div>')
            i = j
            continue
        out.append(render_block(page, blocks[i]))
        i += 1
    return "\n".join(out)


# ---------- structure: H1 = panel, H2 = fold ----------

def structure(page):
    """[{h1 block|None, intro: [blocks], folds: [{h2, gist, body}]}]"""
    panels, cur, fold = [], None, None
    blocks = blocks_of(page.tokens)
    i = 0
    while i < len(blocks):
        b = blocks[i]
        t = b[0]
        if t.type == "heading_open" and t.tag == "h1":
            cur = {"h1": b, "intro": [], "folds": []}
            panels.append(cur)
            fold = None
        elif t.type == "heading_open" and t.tag == "h2":
            if cur is None:
                cur = {"h1": None, "intro": [], "folds": []}
                panels.append(cur)
            gist = None
            if i + 1 < len(blocks) and blocks[i + 1][0].type == "paragraph_open":
                gist = blocks[i + 1]
                i += 1
            fold = {"h2": b, "gist": gist, "body": []}
            cur["folds"].append(fold)
        else:
            if cur is None:
                cur = {"h1": None, "intro": [], "folds": []}
                panels.append(cur)
            (fold["body"] if fold else cur["intro"]).append(b)
        i += 1
    if not panels:
        panels.append({"h1": None, "intro": [], "folds": []})
    if any(p["h1"] for p in panels) and panels[0]["h1"] is None and (panels[0]["intro"] or panels[0]["folds"]):
        page.err(panels[0]["intro"][0][0].map[0] + 1 if panels[0]["intro"] else panels[0]["folds"][0]["h2"][0].map[0] + 1,
                 "content before the first # heading; every block must sit under a tab (H1)")
    return panels


def render_fold(page, f):
    h = f["h2"][0]
    line = h.map[0] + 1
    text = heading_text(f["h2"])
    attrs = page.attrs.get(line, {})
    num = re.match(r"^(\d{2})\s+(.*)$", text)
    sid = page.uid(attrs.get("id") or "p-" + slug(num.group(1) if num else text), line, bool(attrs.get("id")))
    title_html = md.renderer.render(f["h2"][1:2], md.options, {})
    if num:
        title_html = re.sub(r"^\s*" + re.escape(num.group(1)) + r"\s+", "", title_html, count=1)
        title_html = f'<span class="n">{num.group(1)}</span>{title_html}'
    gist = ""
    if f["gist"]:
        g = f["gist"]
        gtext = md.renderer.render(g[1:2], md.options, {})
        if len(re.sub(r"<[^>]+>", "", gtext)) > 260:
            page.warn(g[0].map[0] + 1, "gist runs past 260 chars; keep it to one or two lines")
        gist = f'<p class="gist" data-md="{rng(g[0])}">{gtext}</p>'
    last = f["body"][-1][0] if f["body"] else (f["gist"][0] if f["gist"] else h)
    end = last.map[1]
    opened = " open" if "open" in attrs.get("classes", []) else ""
    return (f'<section id="{esc(sid)}" data-md="{line}-{end}"><details class="fold"{opened}><summary>'
            f'<h2 data-md="{rng(h)}">{title_html}</h2>{gist}</summary>\n'
            f'<div class="fold-body">\n{render_blocks(page, f["body"])}\n</div></details></section>')


def panel_id(page, p, n):
    if not p["h1"]:
        return "doc"
    text = heading_text(p["h1"])
    line = p["h1"][0].map[0] + 1
    attrs = page.attrs.get(line, {})
    return attrs.get("id") or TAB_IDS.get(text.lower()) or slug(text)


def build(page):
    meta = page.meta
    ml = page.meta_lines
    if not meta:
        page.err(1, "no front matter (--- title: … contract: N ---)")
    for k in ("title", "contract"):
        if not meta.get(k):
            page.err(ml.get(k, 1), f"front matter needs `{k}:`")
    want = contract_version()
    if meta.get("contract") and str(want) != meta["contract"]:
        page.err(ml.get("contract"), f"contract: {meta['contract']} but l3-plan-render CONTRACT.md is contract {want}")
    for k in meta:
        if k not in FRONT_KEYS:
            page.warn(ml[k], f"unknown front matter key `{k}`")
    for t in page.tokens:
        if t.type == "fence" and t.level > 0 and fence_kind(t) in ROUTES:
            page.warn(t.map[0] + 1, f"a ```{fence_kind(t)} fence inside a list or quote renders as plain code; move it to the top level")
    for n, ln in enumerate(page.raw.split("\n"), 1):
        if re.search(r"(?<!`)" + re.escape(PLACEHOLDER) + r"(?!`)", ln):
            page.err(n, f"leftover {PLACEHOLDER}")
    table_relations(page)
    table_diff_cells(page)

    panels = structure(page)
    ids = [panel_id(page, p, i) for i, p in enumerate(panels)]
    for i, pid in enumerate(ids):
        if pid in ids[:i]:
            page.err(panels[i]["h1"][0].map[0] + 1 if panels[i]["h1"] else None, f"two tabs share the id #{pid}")
    order = [TAB_IDS.get(x.strip().lower(), slug(x)) for x in meta.get("tabs", "").split(",") if x.strip()]
    if order and panels[0]["h1"]:
        if sorted(order) != sorted(ids):
            page.err(ml.get("tabs"), f"tabs: lists {order} but the H1 tabs are {ids}")
        else:
            panels = [panels[ids.index(x)] for x in order]
            ids = order
    for pid in ids:
        page.ids.add(pid)

    tabbed = bool(panels[0]["h1"])
    tab_html, panel_html = [], []
    for i, (pid, p) in enumerate(zip(ids, panels)):
        body = []
        if p["intro"]:
            body.append(f'<section class="intro">\n{render_blocks(page, p["intro"])}\n</section>')
        body += [render_fold(page, f) for f in p["folds"]]
        inner = "\n".join(body)
        counted = ""
        if 'class="q"' in inner:
            page.has["questions"] = pid
            inner = ('<div class="qhead"><span class="progress" id="q-progress"></span></div>'
                     '<p class="sync" id="q-sync">Connecting to saved answers…</p>\n' + inner +
                     '\n<div class="row"><button class="btn" id="q-copy" type="button">Copy answers as text</button>'
                     '<span class="saved" id="q-copy-msg"></span></div><pre id="q-copy-text" hidden></pre>')
            counted = '<span class="count"></span>'
        if ' data-c="' in inner:                    # a challenge card
            page.has["challenges"] = pid
            inner = '<p class="sync" id="c-sync">Connecting to saved replies…</p>\n' + inner
            counted = '<span class="count"></span>'
        tools = '<div class="panel-tools"><button type="button" class="btn" data-fold-all>Expand all</button></div>\n' if p["folds"] else ""
        hidden = " hidden" if i and tabbed else ""
        role = f' role="tabpanel" aria-labelledby="tab-{pid}"' if tabbed else ""
        panel_html.append(f'<div class="panel" id="{esc(pid)}"{role}{hidden}>\n{tools}{inner}\n</div>')
        if tabbed:
            h = p["h1"][0]
            label = md.renderer.render(p["h1"][1:2], md.options, {})
            tab_html.append(f'<button type="button" role="tab" id="tab-{esc(pid)}" aria-controls="{esc(pid)}" '
                            f'aria-selected="{"true" if i == 0 else "false"}"{"" if i == 0 else " tabindex=-1"} '
                            f'data-md="{rng(h)}">{label}{counted}</button>')

    def fm(key, tag, cls, content):
        return f'<{tag} class="{cls}" data-md="{ml[key]}-{ml[key]}">{content}</{tag}>' if meta.get(key) else ""

    chips = [c.strip() for c in meta.get("chips", "").split("|") if c.strip()]
    chip_html = (f'<div class="chips" data-md="{ml["chips"]}-{ml["chips"]}">' +
                 "".join(f'<span class="chip{" key" if i == 0 else ""}">{inline(c)}</span>' for i, c in enumerate(chips)) +
                 "</div>") if chips else ""
    h1_key = "h1" if meta.get("h1") else "title"
    header = ("<header class=\"top\">\n" + fm("eyebrow", "span", "eyebrow", inline(meta.get("eyebrow"))) +
              (f'<h1 data-md="{ml[h1_key]}-{ml[h1_key]}">{inline(meta.get(h1_key))}</h1>' if meta.get(h1_key) else "") +
              fm("summary", "p", "summary", inline(meta.get("summary"))) + chip_html +
              (f'\n<nav class="tabs" role="tablist" aria-label="Sections">\n' + "\n".join(tab_html) + "\n</nav>" if tabbed else "") +
              "\n</header>")

    assets = list(dict.fromkeys(p for kind, r in ROUTES.items() if kind in page.used for p in r.assets()))
    css = [f'<style id="{p.stem}-css">\n{p.read_text().strip()}\n</style>' for p in assets if p.suffix == ".css"]
    css.append(f'<style id="plan-css">\n{(ASSETS / "plan.css").read_text().strip()}\n</style>')
    js = "".join(f'<script id="{p.stem}-js">\n{p.read_text().strip()}\n</script>\n' for p in assets if p.suffix == ".js")
    state = {}
    sp = state_path(page.path)
    if sp.exists():
        try:
            state = json.loads(sp.read_text() or "{}")
            if not isinstance(state, dict):
                raise ValueError("not a JSON object")
        except (ValueError, OSError) as e:
            page.warn(None, f"{sp.name} is not valid JSON ({e}); rendering without saved state")
    state_json = json.dumps(state, ensure_ascii=False).replace("<", "\\u003c")
    body = (f'<div class="page">\n{header}\n' + "\n".join(panel_html) + "\n</div>\n")
    doc = ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">\n"
            f"<title>{esc(meta.get('title', page.path.stem))}</title>\n"
            f'<meta name="generator" content="claude-plan-pilot l3-plan-render, contract {want}">\n'
            f'<meta name="plan-md" content="{esc(page.path.name)}">\n<meta name="plan-build" content="@STAMP@">\n'
            f"{FONTS}\n" + "\n".join(css) + "\n</head><body>\n"
            f"<!-- generated from {esc(page.path.name)} by l3-plan-render; edit the .md, not this file -->\n"
            + body +
            f'<script type="application/json" id="plan-state">{state_json}</script>\n'
            f'<script id="plan-js">\n{(ASSETS / "plan.js").read_text().strip()}\n</script>\n{js}</body></html>\n')
    return doc.replace("@STAMP@", hashlib.sha1(doc.encode()).hexdigest()[:12], 1)


# ---------- commands ----------

def load(path):
    p = Path(path)
    if not p.exists():
        sys.exit(f"render.py: {p} not found")
    try:
        text = p.read_text()
    except UnicodeDecodeError as e:
        sys.exit(f"render.py: {p} is not valid UTF-8 ({e.reason} at byte {e.start})")
    except OSError as e:
        sys.exit(f"render.py: can't read {p}: {e.strerror}")
    page = Page(p, text)
    out = build(page)
    return page, out


def report(page):
    for e in page.errors:
        print(f"ERROR {e}")
    for w in page.warns:
        print(f"warn  {w}")


def cmd_check(a):
    page, _ = load(a.md)
    report(page)
    if not page.errors:
        print(f"ok · {len(page.qids)} question(s) · {len(page.spec_ids)} figure spec(s)"
              + (f" · {len(page.warns)} warning(s)" if page.warns else ""))
    sys.exit(1 if page.errors else 0)


def cmd_build(a):
    page, out = load(a.md)
    report(page)
    if page.errors:
        sys.exit(f"render.py: {len(page.errors)} error(s); {html_path(a.md).name} not written")
    dest = Path(a.out) if a.out else html_path(a.md)
    atomic_write(dest, out)
    print(f"wrote {dest} ({len(out) // 1024} KB) from {Path(a.md).name}"
          + (f" · {len(page.warns)} warning(s)" if page.warns else ""))


def components_md():
    v = contract_version()
    rows = []
    for c in COMPONENTS:
        if c.get("hidden"):
            continue
        cell = lambda s: s.replace("|", "\\|")  # noqa: E731
        rows.append(f"| {c['name']} | {cell(c['write'])} | {cell(c['renders'])} | {cell(c['notes'])} |")
    return (f"---\ntitle: Components available\ncontract: {v}\ndoc: components\nskill: l3/l3-plan-render\n"
            f"summary: Every markdown construct l3-plan-render turns into HTML. Generated by `render.py components --write` from the render.py registry; never edit by hand.\n"
            f"chips: contract {v} | generated\n---\n"
            f"# Components\n\n"
            f"## Component table {{#table .open}}\n"
            f"Write the left column in plan.md; the renderer produces the right. Full syntax: `l3/l3-plan-render/CONTRACT.md`.\n\n"
            f"| Component | Write in .md | Renders as | Notes |\n|---|---|---|---|\n" + "\n".join(rows) + "\n")


def cmd_components(a):
    text = components_md()
    if a.write:
        atomic_write(COMPONENTS_DOC, text)
        print(f"wrote {COMPONENTS_DOC}")
    else:
        sys.stdout.write(text)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("build", "check", "components", "-h", "--help"):
        argv.insert(0, "build")
    ap = argparse.ArgumentParser(prog="render.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="check, then write the HTML")
    b.add_argument("md")
    b.add_argument("-o", "--out", help="write here instead of beside the .md")
    b.set_defaults(fn=cmd_build)
    c = sub.add_parser("check", help="lint only")
    c.add_argument("md")
    c.set_defaults(fn=cmd_check)
    k = sub.add_parser("components", help="the component table from the registry")
    k.add_argument("--write", action="store_true", help=f"write {COMPONENTS_DOC.relative_to(ROOT)}")
    k.set_defaults(fn=cmd_components)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
