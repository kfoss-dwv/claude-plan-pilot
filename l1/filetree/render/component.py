"""```filetree <root> fence: one `A|M|D path — reason` line per file -> an explorer tree with a card per file."""
import re

from plan_engine import esc, fence_lines, inline, rng

FENCE = "filetree"
VERSION = 1
ASSETS = ["assets/filetree.css", "assets/filetree.js"]
COMPONENT = {"name": "File tree", "fence": FENCE,
             "write": "```` ```filetree apps/web ```` then one `A|M|D path — reason` line per file (A add, M modify, D delete); indented lines under it are that file's details (inline markdown); `… dir` marks other files in dir as unchanged",
             "renders": "`Explorer · <root>` tree, folders from the common prefixes, open; a dot per file (A green, M amber, D red outline + struck name). Clicking a file shows its card: badge, path, reason, details",
             "notes": "The Files section of a plan: one fence for every path the work touches. Every row carries its line's `data-md`, so rows can be commented on. An unknown letter, a duplicate path, or a detail line before any file fails check. Replaces a `files` fence per fold."}

LINE = re.compile(r"^(\S+)\s+(\S+)(?:\s+(?:—|--)\s+(.*))?$")
KINDS = {"A": ("a", "Added"), "M": ("m", "Modified"), "D": ("d", "Deleted")}
UNCHANGED = ("…", "...")
FOLDER = ('<svg class="ft-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>')
FILE = ('<svg class="ft-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/></svg>')


def check(page, tok, args):
    first = tok.map[0] + 2
    files, seen, cur = [], {}, None
    for i, ln in enumerate(fence_lines(tok)):
        n = first + i
        if not ln.strip():
            continue
        if ln[:1].isspace():
            if cur is None:
                page.err(n, "filetree: a detail line before any file line")
            else:
                cur["details"].append((ln.strip(), n))
            continue
        m = LINE.match(ln.strip())
        if not m:
            page.err(n, "filetree: a line is `A|M|D path — reason` or `… dir`")
            cur = None
            continue
        mark, path, reason = m.groups()
        path = path.strip("/")
        if mark in UNCHANGED:
            files.append({"mark": "…", "path": path, "reason": reason or "", "line": n, "details": []})
            cur = None
            continue
        if mark not in KINDS:
            page.err(n, f"filetree: unknown change {mark!r}; use A (add), M (modify), D (delete) or … (unchanged)")
            cur = None
            continue
        if path in seen:
            page.err(n, f"filetree: {path} is also listed on line {seen[path]}")
        seen.setdefault(path, n)
        cur = {"mark": mark, "path": path, "reason": reason or "", "line": n, "details": []}
        files.append(cur)
    if not any(f["mark"] in KINDS for f in files):
        page.err(tok.map[0] + 1, "filetree: no `A|M|D path` lines")
        return None
    return files


def tree_of(files):
    """Nested {"dirs": {name: node}, "rows": [file]}; a folder with one child folder and no files merges into it."""
    root = {"dirs": {}, "rows": []}
    for f in files:
        parts = f["path"].split("/")
        node = root
        for d in (parts if f["mark"] == "…" else parts[:-1]):
            node = node["dirs"].setdefault(d, {"dirs": {}, "rows": []})
        node["rows"].append(f)

    def squash(name, node):
        while len(node["dirs"]) == 1 and not node["rows"]:
            (child, sub), = node["dirs"].items()
            name, node = f"{name}/{child}", sub
        return name, {"dirs": dict(squash(k, v) for k, v in node["dirs"].items()), "rows": node["rows"]}
    return {"dirs": dict(squash(k, v) for k, v in root["dirs"].items()), "rows": root["rows"]}


def count(node):
    return sum(f["mark"] in KINDS for f in node["rows"]) + sum(count(d) for d in node["dirs"].values())


def rows_html(node, order):
    out = []
    for name, sub in node["dirs"].items():
        out.append(f'<details class="ft-dir" open><summary class="ft-row">{FOLDER}<span class="ft-n">{esc(name)}</span>'
                   f'<span class="ft-c">{count(sub)}</span></summary>\n<div class="ft-kids">\n{rows_html(sub, order)}\n</div></details>')
    for f in node["rows"]:
        span = f'{f["line"]}-{f["details"][-1][1] if f["details"] else f["line"]}'
        if f["mark"] == "…":
            note = inline(f["reason"]) if f["reason"] else "other files unchanged"
            out.append(f'<div class="ft-row ft-same" data-md="{span}"><span class="ft-n">… {note}</span></div>')
            continue
        i = order[id(f)]
        cls, _ = KINDS[f["mark"]]
        name = f["path"].rsplit("/", 1)[-1]
        out.append(f'<div class="ft-row ft-file ft-{cls}{" on" if i == 0 else ""}" role="button" tabindex="0" data-i="{i}" data-md="{span}">'
                   f'{FILE}<span class="ft-n">{esc(name)}</span><span class="ft-dot ft-{cls}"></span></div>')
    return "\n".join(out)


def card_html(f, i, root):
    cls, label = KINDS[f["mark"]]
    ext = f["path"].rsplit(".", 1)[-1].upper()[:4] if "." in f["path"].rsplit("/", 1)[-1] else ""
    full = f"{root}/{f['path']}" if root else f["path"]
    span = f'{f["line"]}-{f["details"][-1][1] if f["details"] else f["line"]}'
    details = ("<ul class=\"ft-details\">" + "".join(f'<li data-md="{n}-{n}">{inline(t)}</li>' for t, n in f["details"]) + "</ul>"
               if f["details"] else "")
    reason = f'<p class="ft-why">{inline(f["reason"])}</p>' if f["reason"] else ""
    return (f'<div class="ft-card{" on" if i == 0 else ""}" data-i="{i}" data-md="{span}">'
            f'<div class="ft-head"><div class="ft-tile">{FILE}<span>{esc(ext)}</span></div><div>'
            f'<div class="ft-title ft-{cls}">{esc(f["path"].rsplit("/", 1)[-1])}</div>'
            f'<span class="ft-badge ft-b{f["mark"]}">{label}</span></div></div>'
            f'<code class="ft-path">{esc(full)}</code>{reason}{details}</div>')


def render(page, tok, files, cells=()):
    root = " ".join(tok.info.split()[1:]).strip("/")
    order = [f for f in files if f["mark"] in KINDS]
    counts = {m: sum(f["mark"] == m for f in order) for m in KINDS}
    legend = "".join(f'<span><span class="ft-dot ft-{KINDS[m][0]}"></span>{KINDS[m][1]} {counts[m]}</span>' for m in KINDS if counts[m])
    head = f'<div class="ft-top"><span class="ft-label">Explorer{" · " + esc(root) if root else ""}</span><span class="ft-legend">{legend}</span></div>'
    cards = "\n".join(card_html(f, i, root) for i, f in enumerate(order))
    return (f'<div class="filetree" data-md="{rng(tok)}">\n{head}\n<div class="ft-grid">\n'
            f'<div class="ft-tree">\n{rows_html(tree_of(files), {id(f): i for i, f in enumerate(order)})}\n</div>\n<div class="ft-cards">\n{cards}\n</div>\n</div></div>')
