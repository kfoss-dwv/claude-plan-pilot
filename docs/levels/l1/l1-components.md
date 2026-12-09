---
title: L1 components
contract: 2
doc: skill
skill: l1/route.py
status: landed
summary: Every fence component lives in `l1/<name>/render/component.py`, routed by `l1/route.py`. render.py looks the fence word up and never names a component, so adding one is a folder plus a route line, with no L3 edit.
chips: L1 | free | contract 2
---
## Route {#route .open}
`l1/route.py` is the only place a fence word exists.

Each route names the component's `render` folder, the `draw` script it calls (flow and erd have one), and two flags the engine handles for any component: `notes` (the `###` sections after the fence, to the fold's end, are handed to `render` as cells) and `group` (a run of these fences is wrapped in one `<div class="cards|ledgers">`).

```py l1/route.py
ROUTES = {
    "flow":       {"render": "flow/render",       "draw": "flow/draw/scripts/flow.py", "notes": True},
    "erd":        {"render": "erd/render",        "draw": "erd/draw/scripts/erd.py"},
    "testflow":   {"render": "testflow/render",   "draw": "flow/draw/scripts/flow.py", "notes": True},
    "files":      {"render": "files/render"},
    "filetree":   {"render": "filetree/render"},
    "question":   {"render": "question/render",   "group": "cards"},
    "challenge":  {"render": "challenge/render",  "group": "cards"},
    "ledger":     {"render": "ledger/render",     "group": "ledgers"},
    "html-block": {"render": "html-block/render"},
}
```

`load_all()` imports each `component.py` once and hands it its draw script as `DRAW`. `deps()` lists every file a routed render reads; serve.py rebuilds a page when one is newer than it.

## Component shape {#shape}
Every `component.py` exports the same six names.

```pseudo-py l1/<name>/render/component.py
from plan_engine import esc, inline, rng            # the engine API (CONTRACT.md, Engine API)

FENCE = "filetree"
VERSION = 1                                         # bump when an old fence would render differently
ASSETS = ["assets/filetree.css"]                    # css / js, inlined once per page that uses the fence
COMPONENT = {"name": "File tree", "fence": FENCE, "write": "…", "renders": "…", "notes": "…"}

def check(page, tok, args):                         # parsed input, or None after page.err(...)
    ...

def render(page, tok, parsed, cells=()):            # cells: the ### notes, when the route sets notes
    return f'<div class="filetree" data-md="{rng(tok)}">…</div>'
```

`check` returning None, or `check` / `render` raising, makes the engine draw a red callout with the last error; the build carries on. `render` may call only the Engine API on `page`. `COMPONENT` (a dict, or a list of rows) feeds `docs/COMPONENTS_AVAILABLE.md`.

## Adding one {#adding}
A folder, a route line, a regenerated table. No L3 edit and no husky prompt.

1. `l1/<name>/render/component.py` with the six names, plus `assets/` if it has css or js (plan.css tokens only).
2. One line in `ROUTES`.
3. `python3 l3/l3-plan-render/scripts/render.py components --write`.
4. `python3 -m unittest discover -s tests`: `test_l1_route.py` checks every route loads, exports its contract, has its assets, and that COMPONENTS_AVAILABLE.md is current.

`git diff --stat -- l3/` stays empty. A change to tables, code blocks, tabs, comments, serve or the Engine API is still L3.

## Components {#components}
What each fence holds today; full syntax in `docs/COMPONENTS_AVAILABLE.md`.

| fence | folder | flags | notes |
|---|---|---|---|
| `flow` | `flow/render` + `flow/draw` | notes | one spec, one figure; `### <node id>` notes for the Enlarge viewer |
| `erd` | `erd/render` + `erd/draw` | | column ids `table.col` point at their spec line |
| `testflow` | `testflow/render` | notes | draws through `flow/draw`; `removed` items are on no test path |
| `filetree` | `filetree/render` | | `A\|M\|D path — reason` lines → explorer tree + file cards; css + js assets |
| `files` | `files/render` | | path + `- change` cards; kept for old plans |
| `question` / `challenge` | `question/render`, `challenge/render` | group cards | answer and reply cards |
| `ledger` | `ledger/render` | group ledgers | named-step math |
| `html-block` | `html-block/render` | | links an `.html` file beside the plan (`html-block files-tree.html`, empty body); check fails on an unclosed tag and warns per `style=` |
