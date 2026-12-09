"""```files fence: a path line, then `- change` lines; one card per file. Kept for old plans; new plans use filetree."""
from plan_engine import esc, fence_lines, inline, rng

FENCE = "files"
VERSION = 1
ASSETS = []
COMPONENT = {"name": "Files list", "fence": FENCE, "write": "```` ```files ````: a path line, then `- change` lines",
             "renders": "file cards, one line per change", "notes": "Work folds."}


def check(page, tok, args):
    first = tok.map[0] + 2
    files, cur = [], None
    for i, ln in enumerate(fence_lines(tok)):
        if not ln.strip():
            continue
        if ln.lstrip().startswith("- "):
            if cur is None:
                page.err(first + i, "files: a change line before any path line")
                continue
            cur["changes"].append((ln.lstrip()[2:], first + i))
        else:
            cur = {"path": ln.strip(), "line": first + i, "changes": []}
            files.append(cur)
    return files


def render(page, tok, files, cells=()):
    o = [f'<div class="files" data-md="{rng(tok)}">']
    for f in files:
        end = f["changes"][-1][1] if f["changes"] else f["line"]
        o.append(f'<div class="file" data-md="{f["line"]}-{end}"><div class="path">{esc(f["path"])}</div><ul>'
                 + "".join(f'<li data-md="{ln}-{ln}">{inline(t)}</li>' for t, ln in f["changes"]) + "</ul></div>")
    o.append("</div>")
    return "".join(o)
