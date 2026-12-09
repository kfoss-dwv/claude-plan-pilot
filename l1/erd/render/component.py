"""```erd fence: a schema JSON spec drawn by ../draw/scripts/erd.py."""
import contextlib
import io
import json

DRAW = None            # erd.py, set by l1/route.py
FENCE = "erd"
VERSION = 1
ASSETS = []
COMPONENT = {"name": "Charts (erd)", "fence": FENCE, "write": "```` ```erd ```` fence", "renders": "ERD figure",
             "notes": "Tables tag `data-node=\"table\"`, columns `data-node=\"table.col\"`.", "hidden": True}

GRID_MAX = 40          # table columns; beyond this the layout loops for minutes
COORD_MAX = 20000


def spec_problem(spec):
    """A reason the spec can't be drawn, or None. Guards erd.py against hangs and dup ids."""
    def small(v, lo, hi):
        return v is None or (isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi)
    tables = spec.get("tables")
    if not isinstance(tables, list) or not tables:
        return 'needs a "tables" list'
    if not all(isinstance(c, str) or (isinstance(c, dict) and c.get("name")) for t in tables if isinstance(t, dict) for c in t.get("cols") or []):
        return 'every column needs a "name"'
    if not all(isinstance(t, dict) and (t.get("name") or t.get("id")) for t in tables):
        return 'every table needs a "name"'
    ids = [t.get("id") or t.get("name") for t in tables]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        return f"duplicate table id(s) {dup}"
    for t in tables:
        if not small(t.get("col"), 0, GRID_MAX) or not all(small(t.get(k), 0, COORD_MAX) for k in ("x", "y", "w")):
            return f"table {t.get('name')}: col must be 0-{GRID_MAX}, x/y/w 0-{COORD_MAX}"
    return None


def check(page, tok, args):
    line = tok.map[0] + 1
    spec = page.json(tok)
    if spec is None:
        return None
    problem = spec_problem(spec)
    if problem:
        page.err(line, f"erd: {problem}")
        return None
    sid = spec.get("id")
    if not sid:
        page.err(line, "erd spec needs an \"id\" (prefixes its svg ids; unique per page)")
    elif sid in page.spec_ids:
        page.err(line, f"duplicate erd spec id {sid!r}")
    page.spec_ids.append(sid)
    return spec


def render(page, tok, spec, cells=()):
    line = tok.map[0] + 1
    spec = dict(spec)
    caption = spec.pop("caption", "")
    caption = caption if isinstance(caption, str) else json.dumps(caption)
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            figs = [DRAW.figure(spec)[1]]
    except SystemExit as e:
        page.err(line, f"erd: {e}")
        return page.bad(tok, "erd failed", e)
    except Exception as e:  # a malformed spec the drawer didn't guard against
        page.err(line, f"erd: {type(e).__name__}: {e}")
        return page.bad(tok, "erd failed", e)
    for w in err.getvalue().splitlines():
        page.warn(line, w.strip())
    return page.figure("erd", tok, figs, caption, dotted=True)
