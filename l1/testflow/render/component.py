"""```testflow <flow id> fence: a page's flow chart with tests laid on it as paths, plus `### <node id>` step notes."""
import contextlib
import io
import json
import re

from plan_engine import esc, fence_lines, rng

DRAW = None            # flow.py, set by l1/route.py
FENCE = "testflow"
VERSION = 2
ASSETS = []
COMPONENT = {"name": "Test flow", "fence": FENCE,
             "write": "```` ```testflow send ```` naming a flow fence's `\"id\"`, then one `T20 cool [via a,b]` line per test: its id and the node it ends on. `### <node id>` sections after it, to the end of the fold, are that step's notes; a `---` line splits a note into before and after the step's tests; a code fence naming a test id (```` ```ts path T20 ````) is that test's code",
             "renders": "the flow again with test coverage: uncovered steps and edges dashed amber, a test count on each stop node, step notes in a fold. Enlarge opens it full page with a side panel per step",
             "notes": "Draws the flow; its `removed` items are not on any test path. A test's details are the GFM table row whose first cell is its id. Click a stop node, then a test ending there, to light its path. A path contained in every other is taken without `via`; no path, or several otherwise, fails check."}

TF_LINE = re.compile(r"^(\S+)\s+(\S+)(?:\s+via\s+(\S.*))?$")


def flow_spec(page, fid):
    """The (fence token, spec) of the page's ```flow fence whose "id" is fid."""
    flow = page.component("flow")
    for t in page.tokens:
        if t.type == "fence" and (t.info.split() or [""])[0] == flow.FENCE:
            try:
                spec = json.loads(t.content)
            except ValueError:
                continue
            if isinstance(spec, dict) and spec.get("id") == fid and not flow.spec_problem(spec):
                return t, spec
    return None, None


def flow_graph(spec):
    """Nodes, edges and entry points of the flow as proposed: a `removed` item is today's only, so no test walks it."""
    keep = lambda x: isinstance(x, dict) and x.get("state") != "removed"  # noqa: E731
    nodes = {n["id"]: n for n in spec["nodes"] if keep(n)}
    edges = [(e["from"], e["to"]) for e in spec.get("edges") or []
             if keep(e) and e.get("from") in nodes and e.get("to") in nodes]
    targets = {b for _, b in edges}
    starts = [i for i, n in nodes.items() if n.get("shape") == "start"] or [i for i in nodes if i not in targets]
    return nodes, edges, starts


def flow_paths(graph, end, via, cap=64):
    """Every simple path from an entry to `end` that passes through all of `via` (at most cap+1)."""
    _, edges, starts = graph
    found = []

    def walk(path):
        if len(found) > cap:
            return
        if path[-1] == end:
            if all(v in path for v in via):
                found.append(path)
            return
        for a, b in edges:
            if a == path[-1] and b not in path:
                walk(path + [b])
    for s in starts:
        walk([s])
    return found


def check(page, tok, args):
    line = tok.map[0] + 1
    fid = args[0] if args else ""
    if not fid:
        page.err(line, "testflow: name the flow it lays tests on: ```testflow <flow id>")
        return None
    ftok, spec = flow_spec(page, fid)
    if not spec:
        page.err(line, f'testflow: no ```flow fence with "id": "{fid}" on this page')
        return None
    return {"fid": fid, "ftok": ftok, "spec": spec}


def tests_of(page, tok, fid, graph):
    """One dict per `T20 end [via a,b]` line that resolves to exactly one path; errors for the rest."""
    line = tok.map[0] + 1
    nodes = graph[0]
    rows = page.table_rows()
    tests, seen = [], set()
    for i, raw in enumerate(fence_lines(tok)):
        ln, n = raw.strip(), line + 1 + i
        if not ln or ln.startswith("#"):
            continue
        m = TF_LINE.match(ln)
        if not m:
            page.err(n, f"testflow: `{ln}` is not `<test id> <end node> [via node,node]`")
            continue
        tid, end, via = m.group(1), m.group(2), [v for v in re.split(r"[,\s]+", m.group(3) or "") if v]
        unknown = [x for x in [end, *via] if x not in nodes]
        if unknown:
            page.err(n, f"testflow {fid}: {', '.join(unknown)} is not a node of flow {fid}")
            continue
        if tid in seen:
            page.err(n, f"testflow {fid}: {tid} is listed twice")
            continue
        seen.add(tid)
        paths = flow_paths(graph, end, via)
        short = min(paths, key=len) if len(paths) > 1 else None
        if short and sum(len(p) == len(short) for p in paths) == 1 and all(set(short) <= set(p) for p in paths):
            paths = [short]                          # every other path is a detour through this one; a detour names it with via
        if not paths:
            page.err(n, f"testflow {fid}: no path from the entry reaches {end}" + (f" via {', '.join(via)}" if via else ""))
            continue
        if len(paths) > 1:
            fork = sorted({x for p in paths for x in p} - set.intersection(*(set(p) for p in paths)))
            page.err(n, f"testflow {fid}: {len(paths)} paths reach {end}; add `via` with one of {', '.join(fork[:6])}")
            continue
        row = rows.get(tid)
        if not row:
            page.warn(n, f"testflow {fid}: {tid} has no table row on this page (a row whose first cell is {tid})")
        tests.append({"id": tid, "end": end, "path": paths[0], "md": f"{row[0]}-{row[0]}" if row else f"{n}-{n}",
                      "fields": row[1] if row else []})
    return tests


def render(page, tok, parsed, cells=()):
    fid, ftok, spec = parsed["fid"], parsed["ftok"], parsed["spec"]
    graph = flow_graph(spec)
    nodes = graph[0]
    tests = tests_of(page, tok, fid, graph)

    drawn = {k: v for k, v in spec.items() if k != "caption"}
    drawn["id"] = f"{fid}-tests"                     # the Plan tab's figure keeps the plain svg ids
    try:
        with contextlib.redirect_stderr(io.StringIO()):    # the flow fence itself reports layout warnings
            fig = DRAW.figure(drawn)[1]
    except (SystemExit, Exception) as e:
        page.err(tok.map[0] + 1, f"testflow: flow {fid} failed to draw: {e}")
        return page.bad(tok, "Bad testflow", f"flow {fid} failed to draw: {e}")
    body = page.tag_figure(ftok, [fig])

    page.test_ids = {t["id"] for t in tests}
    notes = page.side_notes(f"testflow {fid}", fid, nodes, cells, "a cell heading is a node id")
    page.test_ids = set()
    notes_html = (f'<details class="tf-notes"><summary>Step notes ({len(notes)})</summary>\n' + "\n".join(notes) +
                  "\n</details>\n") if notes else ""

    data = {"flow": fid, "order": list(nodes), "edges": [f"{a}>{b}" for a, b in graph[1]],
            "nodes": page.node_data(nodes), "tests": tests}
    stops = [i for i, n in nodes.items() if n.get("shape") == "stop"]
    covered = len({t["end"] for t in tests} & set(stops))
    stat = f'{len(tests)} test{"" if len(tests) == 1 else "s"} · {covered}/{len(stops)} stops covered'
    data_json = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<div class="testflow" data-md="{rng(tok)}" data-flow="{esc(fid)}">\n'
            f'<p class="tf-stat">{esc(stat)}</p>\n'
            f'<div class="fig fig-flow" data-md="{rng(ftok)}">\n{body}\n</div>\n{notes_html}'
            f'<script type="application/json" class="tf-data">{data_json}</script>\n'
            f'</div>')
