"""```flow fence: a logic-flow JSON spec drawn by ../draw/scripts/flow.py, plus optional `### <node id>` notes."""
import contextlib
import io
import json

from plan_engine import esc

DRAW = None           # flow.py, set by l1/route.py
FENCE = "flow"
VERSION = 2
ASSETS = []
COMPONENT = [
    {"name": "Charts", "fence": FENCE, "write": "```` ```flow ```` or ```` ```erd ```` fence holding the l1 JSON spec, optional `\"caption\"` key",
     "renders": "one inline SVG figure per fence from l1-flow-svg / l1-erd-svg, CSS inlined once per page",
     "notes": "One spec, one figure. A flow shows change with `state` (`new`, `changed`, `removed`) on its items; an erd uses `variant` on tables and joins (`new`, `changed`, `legacy`) and `state` on columns. Every node carries `data-node` + `data-md` (the line of its `\"id\"`), so it can be commented on. Enlarge opens it full page: drag to pan, scroll to zoom."},
    {"name": "Flow node notes", "write": "`### <node id>` sections right after a ```` ```flow ```` fence, to the end of the fold: that node's notes (prose, tables, code)",
     "renders": "nothing on the page: the notes stay hidden, the Enlarge button counts them, and in the full-page viewer a dot marks each noted node; clicking a node opens its note in the side panel",
     "notes": "Same side panel as a test flow, with no tests. A heading that isn't a node id of that flow fails check."},
]

GRID_MAX = 40          # containers; beyond this the l1 layout loops for minutes


def spec_problem(spec):
    """A reason the spec can't be drawn, or None. Guards flow.py against hangs and dup ids."""
    def small(v, lo, hi):
        return v is None or (isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi)
    nodes = spec.get("nodes")
    if not isinstance(nodes, list) or not all(isinstance(n, dict) and n.get("id") for n in nodes):
        return 'every node needs an "id"'
    ids = [n["id"] for n in nodes]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        return f"duplicate node id(s) {dup}"
    if len(nodes) > 400:
        return "more than 400 nodes"
    for c in spec.get("containers") or []:
        if not isinstance(c, dict) or not all(small(c.get(k), 0, GRID_MAX) for k in ("row", "col")) \
                or not all(small(c.get(k), 1, GRID_MAX) for k in ("rowspan", "colspan")):
            return f"container {c.get('id') if isinstance(c, dict) else c!r}: row/col must be 0-{GRID_MAX}, spans 1-{GRID_MAX}"
    return None


def check(page, tok, args):
    line = tok.map[0] + 1
    spec = page.json(tok)
    if spec is None:
        return None
    problem = spec_problem(spec)
    if problem:
        page.err(line, f"flow: {problem}")
        return None
    sid = spec.get("id")
    if not sid:
        page.err(line, "flow spec needs an \"id\" (prefixes its svg ids; unique per page)")
    elif sid in page.spec_ids:
        page.err(line, f"duplicate flow spec id {sid!r}")
    page.spec_ids.append(sid)
    return spec


def figure(page, tok, spec):
    """The chart's .fig, or a red callout when flow.py can't draw it."""
    line = tok.map[0] + 1
    spec = dict(spec)
    caption = spec.pop("caption", "")
    caption = caption if isinstance(caption, str) else json.dumps(caption)
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            figs = [DRAW.figure(spec)[1]]
    except SystemExit as e:
        page.err(line, f"flow: {e}")
        return page.bad(tok, "flow failed", e)
    except Exception as e:  # a malformed spec the drawer didn't guard against
        page.err(line, f"flow: {type(e).__name__}: {e}")
        return page.bad(tok, "flow failed", e)
    for w in err.getvalue().splitlines():
        page.warn(line, w.strip())
    return page.figure("flow", tok, figs, caption)


def render(page, tok, spec, cells=()):
    """The chart; with `### <node id>` cells, the notes ride along hidden until the viewer shows one."""
    fig = figure(page, tok, spec)
    if not cells:
        return fig
    nodes = {n["id"]: n for n in spec["nodes"]}
    fid = str(spec.get("id", ""))
    notes = page.side_notes(f"flow {fid}", fid, nodes, cells, "a note heading after a flow is a node id")
    data = {"flow": fid, "order": list(nodes), "nodes": page.node_data(nodes), "notes": [c[0] for c in cells if c[0] in nodes]}
    data_json = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<div class="flownotes" data-flow="{esc(fid)}">\n{fig}\n<div class="fn-notes" hidden>\n' + "\n".join(notes) +
            f'\n</div>\n<script type="application/json" class="fn-data">{data_json}</script>\n</div>')
