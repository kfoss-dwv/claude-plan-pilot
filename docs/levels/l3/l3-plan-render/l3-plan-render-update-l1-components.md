---
title: L1 components update
contract: 2
type: l2-adapter-pre-determined-plan-write
doc: update
skill: l3/l3-plan-render
status: planned
eyebrow: claude-plan-pilot · l1-components · 2026-12-08
h1: Fence components move out of the locked renderer into L1, and a flow draws one figure.
summary: Every fence component moves from `render.py` into `l1/<name>/render`, routed by `l1/route.py`, so adding one never edits L3. `flow.py` drops before/after: one spec draws one figure, change is shown by state, and Enlarge works on every flow. `html-block` links an `.html` file, a new `filetree` fence draws the Files tree, and table cells take diff markers.
chips: L3 major render change (once) | L1 + L2 | contract 1 → 2 | 8 plans migrate
tabs: plan
---
# Plan

## Context {#p-context}
`render.py` names every component, so a new fence is an L3 edit. A before/after flow draws Today and Proposed into one `.fig`, and Enlarge opens only the first.

The fence map, the loader and the per-component branches in `render_blocks` are all inside the locked file:

```py l3/l3-plan-render/scripts/render.py:1015 before
FENCES = {"flow": chart, "erd": chart, "testflow": testflow, "question": question_card, "challenge": challenge_card,
          "files": files_list, "ledger": ledger, "html-block": html_block}
assert {c["fence"] for c in COMPONENTS if c.get("fence")} == set(FENCES)
```

Enlarge takes the first svg in the `.fig`, so for a two-view flow it opens only Today:

```js l3/l3-plan-render/assets/plan.js:486 before
  function openViewer(fig, opener) {
    const svg = $('svg', fig);
```

In the checkout-verification plan, the five `html-block`s are 85k of its 153k characters, mostly inline `style=` attributes. Classes and components fix that, not a different host format.

## Flow {#p-flow .open}
render.py looks the fence word up in `l1/route.py` and handles `notes` and `group` generically. The component checks and renders, flow draws one figure, and the engine inlines the used components' assets.

```flow
{
 "id": "fence",
 "title": "How a component fence renders after the move",
 "caption": "render.py never names a component: the fence word is looked up in l1/route.py. Blue = new, dashed blue = changed, grey dashed = removed.",
 "containers": [
  {"id": "serve", "label": "L3 · serve.py", "kind": "service", "row": 0, "col": 0, "tag": "locked"},
  {"id": "engine", "label": "L3 · render.py", "kind": "service", "row": 1, "col": 0, "tag": "locked"},
  {"id": "l1", "label": "L1 · route.py + l1/<name>/render", "kind": "service", "row": 1, "col": 1, "tag": "free", "state": "new"},
  {"id": "draw", "label": "L1 · l1/flow/draw", "kind": "service", "row": 2, "col": 1, "tag": "flow.py"}
 ],
 "nodes": [
  {"id": "req", "container": "serve", "shape": "start", "name": "GET a plan page", "sub": "load or poll"},
  {"id": "stale", "container": "serve", "shape": "decision", "name": "stale?", "sub": ["engine + route deps", "+ linked .html"], "state": "changed"},
  {"id": "walk", "container": "engine", "shape": "action", "name": "render_blocks", "sub": "walks a fold's blocks"},
  {"id": "routed", "container": "engine", "shape": "decision", "name": "word in ROUTES?", "sub": "was the FENCES dict", "state": "changed"},
  {"id": "code", "container": "engine", "shape": "stop", "name": "code(page, tok)", "sub": "code · before/after · pseudo", "outcome": "ok"},
  {"id": "hard", "container": "engine", "shape": "action", "name": "hard-coded branches", "sub": ["testflow · flow + ###", "ledger · question · challenge"], "state": "removed"},
  {"id": "gather", "container": "engine", "shape": "action", "name": "notes / group flags", "sub": ["notes: ### cells", "group: run of one word"], "state": "new"},
  {"id": "load", "container": "l1", "shape": "call", "name": "route.load(kind)", "sub": "imports component.py", "state": "new"},
  {"id": "check", "container": "l1", "shape": "action", "name": "component.check", "sub": "parse + errors by line", "state": "new"},
  {"id": "render", "container": "l1", "shape": "action", "name": "component.render", "sub": "HTML + its assets", "state": "new"},
  {"id": "drawfig", "container": "draw", "shape": "call", "name": "flow.figure(spec)", "sub": "one spec → one figure", "state": "changed"},
  {"id": "views", "container": "draw", "shape": "action", "name": "views_for(spec, both)", "sub": "Today + Proposed", "state": "removed"},
  {"id": "assets", "container": "engine", "shape": "action", "name": "inline assets once", "sub": "css / js per used component", "state": "new"},
  {"id": "fig", "container": "engine", "shape": "stop", "name": "one .fig per fence", "sub": "Enlarge opens this figure", "outcome": "ok", "state": "changed"}
 ],
 "edges": [
  {"from": "req", "to": "stale"},
  {"from": "stale", "to": "walk", "label": "yes"},
  {"from": "walk", "to": "routed"},
  {"from": "walk", "to": "hard", "label": "today", "state": "removed"},
  {"from": "routed", "to": "gather", "label": "yes"},
  {"from": "routed", "to": "code", "label": "no"},
  {"from": "gather", "to": "load"},
  {"from": "load", "to": "check"},
  {"from": "check", "to": "render"},
  {"from": "render", "to": "assets"},
  {"from": "render", "to": "drawfig", "label": "flow · erd · testflow"},
  {"from": "drawfig", "to": "views", "state": "removed"},
  {"from": "assets", "to": "fig"}
 ]
}
```

### stale
serve.py rebuilds a page when the `.md`, an engine file, or anything a component reads is newer than the built `.html`. Today the list names `flow.py` and `erd.py` by hand. After the change, `route.deps()` lists every routed component's `component.py`, its assets, and its draw script and css. `self.linked[md]` holds the files the last build read through `page.deps`, such as a linked `html-block` file. Saving `files-tree.html` therefore rebuilds the page. When nothing is newer, the built `.html` is served as is.

```py l3/l3-plan-render/scripts/serve.py:148 before
    def stale(self, md, out):
        if not out.exists():
            return True
        t = out.stat().st_mtime
        deps = [md, render.ASSETS / "plan.css", render.ASSETS / "plan.js", Path(render.__file__), render.FLOW_PY, render.ERD_PY]
        return any(d.exists() and d.stat().st_mtime > t for d in deps)
```
```py l3/l3-plan-render/scripts/serve.py:148 after
    def stale(self, md, out):
        if not out.exists():
            return True
        t = out.stat().st_mtime
        deps = [md, render.ASSETS / "plan.css", render.ASSETS / "plan.js", Path(render.__file__),
                *render.route.deps(), *self.linked.get(md, [])]
        return any(d.exists() and d.stat().st_mtime > t for d in deps)
```

`build()` keeps what the page read: `self.linked[md] = page.deps` after `render.build(page)`.

### routed
The fence's first info word is looked up in the routes loaded from `l1/route.py`. A word that isn't routed is an engine block: code with its locator, a before/after pair, or pseudo-code. `FENCES` and its assert go away. `COMPONENTS` keeps only the engine rows and appends each routed component's `COMPONENT` row, so `render.py components --write` still lists everything.

```py l3/l3-plan-render/scripts/render.py:1028 before
def fence(page, tok):
    kind, *args = tok.info.split() or [""]
    if kind in FENCES:
        return FENCES[kind](page, tok, args)
```
```py l3/l3-plan-render/scripts/render.py:1028 after
def fence(page, tok, cells=()):
    kind, *args = tok.info.split() or [""]
    if kind in ROUTES:
        return page.use(ROUTES[kind], tok, args, cells)    # check → render, records assets
```

### gather
Two route flags replace the four hard-coded branches. `notes`: every `###` after the fence, to the fold's end, is handed to the component as `cells`. testflow always takes them, and flow wraps itself in `.flownotes` only when there are some. `group`: a run of fences with the same word is wrapped in one `<div class="cards|ledgers">`, as today.

```py l3/l3-plan-render/scripts/render.py:1097 before
        if t.type == "fence" and fence_kind(t) == "testflow":
            cells, j = h3_cells(blocks, i + 1)       # each ### after it, to the fold's end, is one step's notes
            out.append(testflow(page, t, t.info.split()[1:], cells))
            i = j
            continue
        if t.type == "fence" and fence_kind(t) == "flow" and i + 1 < len(blocks) and blocks[i + 1][0].tag == "h3":
            cells, j = h3_cells(blocks, i + 1)       # each ### after it, to the fold's end, is one node's notes
            out.append(flow_notes(page, t, cells))
            i = j
            continue
        if t.type == "fence" and fence_kind(t) in ("ledger", "question", "challenge"):
            kind, j = fence_kind(t), i
            group = []
            while j < len(blocks) and blocks[j][0].type == "fence" and fence_kind(blocks[j][0]) == kind:
                group.append(blocks[j][0])
                j += 1
            inner = "\n".join(fence(page, g) for g in group)
            span = f'{group[0].map[0] + 1}-{group[-1].map[1]}'
            out.append(f'<div class="{"ledgers" if kind == "ledger" else "cards"}" data-md="{span}">{inner}</div>')
            i = j
            continue
```
```py l3/l3-plan-render/scripts/render.py:1097 after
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
```

### load
`l1/route.py` is the only place a fence word exists. `render` and `draw` are folders under `l1/`. `load_all()` imports each `render/component.py` once, gives it its draw script as `mod.DRAW`, and returns `{word: Route(kind, mod, notes, group)}`. `deps()` is what serve.py watches. Adding a component means a new folder plus one line here.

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

### render
Each `component.py` has the same shape. `check` parses the fence and reports errors with line numbers; when it returns nothing, the engine renders a bad-spec callout. `render` returns the HTML. It may call only the engine API on `page`, which CONTRACT.md locks and which is the code shared by today's components:

| engine API | for |
|---|---|
| `page.err(line, msg)` / `page.warn(line, msg)` | check output |
| `page.json(tok)` / `page.bad(tok, title, msg)` | parse a JSON spec / the red callout |
| `page.figure(kind, tok, figs, caption)` | `.fig` wrapper + `tag_figure` (node `data-md`) |
| `page.side_notes(fid, nodes, cells)` | today's `step_notes` + `node_data`, used by flow and testflow |
| `page.keyed(tok)` | today's `parse_keyed`, used by question and challenge |
| `page.blocks(blocks)` | render nested markdown (`render_blocks`) |
| `page.spec_ids`, `page.deps` | unique ids, files read |
| `esc`, `inline`, `rng` | escaping, inline markdown, `data-md` ranges |

```pseudo-py l1/filetree/render/component.py
FENCE = "filetree"
VERSION = 1                                # bump when an old fence would render differently
ASSETS = ["assets/filetree.css"]           # inlined once per page that uses the fence
COMPONENT = {"name": "File tree", "fence": FENCE, "write": "…", "renders": "…", "notes": "…"}

def check(page, tok, args):                # → parsed input, or None after page.err(...)
    ...

def render(page, tok, parsed, cells=()):   # cells only when the route sets notes
    return f'<div class="filetree" data-md="{rng(tok)}">…</div>'
```

### drawfig
`flow.py` draws one figure per spec. `state` is a single value (`new`, `changed`, `removed`, `bug`, `focus`, `warn`), and the agent marks the change itself. `only`, per-view `state`/`label`/`sub`/`desc` dicts, `views`, `--view` and the diff view are removed. An old spec fails with a pointer to the migration script instead of quietly drawing something different.

```py l1/l1-flow-svg/scripts/flow.py:91 before
def view_state(item, view):
    s = item.get("state")
    if isinstance(s, dict):
        s = s.get(view) or ((s.get("after") or s.get("before")) if view == "diff" else None)
    if not s and item.get("only") and (view == "diff" or item["only"] == "after"):
        # What only the proposal has is new wherever it shows; what only today has is removed in the diff.
        s = {"before": "removed", "after": "new"}[item["only"]]
    if s and s not in STATES:
        die(f"unknown state {s!r}; use one of {STATES}")
    return s or ""
```
```py l1/flow/draw/scripts/flow.py:91 after
def item_state(item):
    s = item.get("state")
    if item.get("only") or any(isinstance(item.get(k), dict) for k in ("state", "label", "sub")):
        die(f"{item.get('id', item)}: before/after views are gone; run scripts/migrate_flow_views.py")
    if s and s not in STATES:
        die(f"unknown state {s!r}; use one of {STATES}")
    return s or ""
```

`in_view`, `per_view`, `has_views`, `select`'s view filter, `views_for`, `VIEWS` and `VIEW_LABELS` are deleted. `render(spec, view)` becomes `figure(spec)`, which erd already has. testflow's `"after" if has_views(spec) else "flow"` becomes `figure(spec)`.

### assets
The engine inlines the CSS of every component the page used, once each, from the component's `ASSETS` and its draw folder's css. This replaces the two hard-coded flow/erd branches. A component's JS goes in the same way, after `plan.js`. Answer cards, comments and the viewer stay in `plan.js`.

```py l3/l3-plan-render/scripts/render.py:1278 before
    css = []
    if "flow" in page.css:
        css.append(f'<style id="flow-css">\n{(ROOT / "l1/l1-flow-svg/assets/flow.css").read_text().strip()}\n</style>')
    if "erd" in page.css:
        css.append(f'<style id="erd-css">\n{(ROOT / "l1/l1-erd-svg/assets/erd.css").read_text().strip()}\n</style>')
    css.append(f'<style id="plan-css">\n{(ASSETS / "plan.css").read_text().strip()}\n</style>')
```
```py l3/l3-plan-render/scripts/render.py:1278 after
    css = [f'<style id="{name}-css">\n{p.read_text().strip()}\n</style>' for name, p in page.assets if p.suffix == ".css"]
    css.append(f'<style id="plan-css">\n{(ASSETS / "plan.css").read_text().strip()}\n</style>')
```

## Layout {#p-layout}
`l1/<name>/` holds a component. `draw/` is the skill and script (flow and erd only), and `render/` is the fence wrapper.

```text
l1/
├── route.py                fence word → render folder, draw script, flags; deps()
├── flow/
│   ├── draw/               was l1/l1-flow-svg: SKILL.md (name: l1-flow-svg), scripts/flow.py, assets/flow.css, examples/
│   └── render/             component.py
├── erd/
│   ├── draw/               was l1/l1-erd-svg
│   └── render/             component.py
├── testflow/render/        draws through ../../flow/draw
├── files/render/
├── filetree/render/        new: component.py, assets/filetree.css
├── question/render/
├── challenge/render/
├── ledger/render/
└── html-block/render/
```

| fence | moves out of render.py | flags |
|---|---|---|
| `flow` | `chart` :398, `spec_problem` :362, `flow_notes` :717 | notes |
| `erd` | `chart` erd branch | |
| `testflow` | `testflow` :597, `flow_spec` :488, `flow_graph` :501, `flow_paths` :512 | notes |
| `files` | `files_list` :843 | |
| `question` | `question_card` :761 | group cards |
| `challenge` | `challenge_card` :812 | group cards |
| `ledger` | `ledger` :866 | group ledgers |
| `html-block` | `sanitize` :961, `html_block` :968 | |

Code used by more than one component stays in the engine as the API (`tag_figure`, `step_notes`, `node_data`, `h3_cells`, `parse_keyed`). Parse, front matter, tabs and folds, code and before/after pairs, callouts, tables, check lists, the page shell, serve and state, comments and the Enlarge viewer stay in L3.

## 01 Migrate before/after specs {#p-01}
A one-shot script rewrites every old flow spec into what `--view diff` drew, then bumps `contract: 1` to `2`.

```pseudo-py scripts/migrate_flow_views.py
for item in spec["nodes"] + spec["edges"] + spec.get("containers", []) + spec.get("groups", []):
    only = item.pop("only", None)
    for k in ("state", "label", "sub"):
        if isinstance(item.get(k), dict):              # the diff view showed the proposal's value
            item[k] = item[k].get("after") or item[k].get("before")
    if only and not item.get("state"):
        item["state"] = {"after": "new", "before": "removed"}[only]
spec.pop("views", None)
spec["desc"] = per_view(spec.get("desc"))               # dict → its after value
```

- Dry run by default, `--write` to apply. It covers `flow` fences in `.md` files and `.json` examples.
- Targets with views: 7 plans in `~/github/claude-plans` (verification-prefetch, ses-test-compile-fixes, endpoint-params, user-verification-metrics, recurly-refund-fields, upgrade-guard, jump-back-in-seek), `docs/levels/l2/l2-router/l2-router-update-interview-flow.md`, both `l1/flow/draw/examples/*.json`, and `l3/l3-plan-render/tests/fixtures/simple/plan.md`.
- The contract bump covers every `contract: 1` `.md` (24 in claude-plans, plus the plugin docs). `render.py` refuses a contract mismatch at :1205.
- Comments in a plan's `.state.json` keep their old line numbers, and a re-indented spec shifts them. The script keeps one JSON key per line where it can, and prints any plan with open comments.

## 02 html-block links a file {#p-02}
The block is an `.html` file beside the plan. The agent can open and check it on its own, and the plan carries one line instead of the markup.

````text
```html-block files-tree.html
```
````

- The path is relative to the `.md`, must stay inside its folder, and the fence body is empty. An inline body still renders, for tiny blocks.
- `check`: the file exists and parses with `html.parser` with no unclosed tags. It warns once per `style="…"` attribute: use a class.
- `render`: `sanitize` as today, wrapped in `<div class="html-block" data-md="L-L" data-src="files-tree.html">`, and the file is added to `page.deps` so serve rebuilds when it is saved.
- Comments anchor to the whole block, at the fence line in the `.md`. Comments inside the file are not in this plan.

## 03 filetree component {#p-03}
A new `filetree` fence draws the Files explorer from one line per path, replacing the hand-written `.fx` html-block.

````text
```filetree apps/web
M src/components/checkout/CheckoutModal.tsx — gate moves to plan → payment (D11)
  `open()` no longer checks status
  `onContinue` runs the gate before payment
A src/components/email-verification/EmailVerificationModal.tsx — shared panel (D7)
D src/pages/success/UpgradeVerifyModal.tsx — folded into the shared panel
… src/components/checkout
```
````

- The line is `A|M|D path — reason`. Indented lines under it are that file's details, as inline markdown. `… dir` is an "other files unchanged" row.
- It renders as an `Explorer · apps/web` tree with folders from the common prefixes, open by default. Dots are A green, M amber, D red outline with a struck name. Clicking a file shows its card: badge, path, reason, details. Every row carries its line's `data-md`, so rows can be commented on.
- `check`: an unknown letter, a duplicate path, or a detail line before any file is an error.
- The CSS is ported from the checkout plan's `.fx-*` classes into `l1/filetree/render/assets/filetree.css` and uses `plan.css` tokens only. It is the first component to land with no L3 edit.

## 04 Diff cells in tables {#p-04}
A GFM table cell starting with a marker takes the flow's change colour, so a test matrix needs no html-block.

```markdown
| Case | A | B | E | V1 |
|---|---|---|---|---|
| H2 verified: no panel | ✓ | ✓ | + new | + new |
| N Not now exits the host | (S13) | ~ home, not back | (S13) | - dropped |
```

- `+ ` new (blue), `~ ` changed (dashed blue), `- ` removed (grey, struck through), `! ` bug (red). The marker and its space are stripped.
- Tables are engine, so this goes in the one L3 change, as a pass beside `table_relations` (:535). It shrinks the checkout Host cases matrix by about 70 characters per cell.

## 05 L2 writing rules {#p-05 .open}
Writers draw one flow with states, give new or changed nodes a before/after pair and existing nodes today's code, and use `filetree` and diff-cell tables.

```markdown l2/l2-router/references/sections.md:15 before
2. The diagram (`flow` for logic, endpoints, pipelines, infra; `erd` for schema). One
   paragraph above it that reads the diagram; a `"caption"`. Before/after = one spec.
```
```markdown l2/l2-router/references/sections.md:15 after
2. The diagram (`flow` for logic, endpoints, pipelines, infra; `erd` for schema). One
   paragraph above it that reads the diagram; a `"caption"` that names the colours used.
   One figure per fence: draw today's flow with the change on it (`new`, `changed`,
   `removed`). Never a Today figure and a Proposed figure.
```

```markdown l2/l2-router/references/sections.md:38 before
- **English, then code.** Two short paragraphs: what the step is and what its names mean,
  what it reads and writes, when each exit is taken. Then the code for this node only:
  `pseudo-<lang>`, or real code with its locator when it exists. A table (input state → exit
  → tests) when several states fan out.
```
```markdown l2/l2-router/references/sections.md:38 after
- **English, then code.** Two short paragraphs: what the step is and what its names mean,
  what it reads and writes, when each exit is taken. Then the code for this node only,
  by its state: `new` → `pseudo-<lang>` (real code if it exists); `changed` → a
  `before`/`after` pair; unchanged → one block of today's code with its locator, unmarked.
  A table (input state → exit → tests, or callers) when several states fan out.
```

- `sections.md:55` Files: one `filetree` fence (`A|M|D path — reason`) in `## Files`, not a `files` fence per fold. `files` stays for old plans.
- `sections.md:85` Testing: matrices (cases × hosts) are GFM tables with diff cells (`+ new`); notes go under the table, never in cells; html-block only for what a table can't hold, using classes.
- `l2-adapter-simple-code-change/SKILL.md:20`: "One spec; before/after via `"only"` …" becomes "One spec with the change marked by state; one figure."
- `l1/flow/draw/SKILL.md`: the `## Before / after` section (:74) becomes `## Showing change` (one paragraph). `only`, per-view dicts, `views` and `--view` are dropped from the spec reference, CLI and `description`.
- `l2-router/SKILL.md`: `render-contract: 2`.
- New worked example `l2/l2-router/references/examples/checkout-verification/plan.md`, an excerpt of the checkout plan on the new components: the `cm` flow with three notes (changed `canAsk` pair, a new node in pseudo, unchanged `submit` as today's code), its `filetree`, and the Host cases table with diff cells. `sections.md` points to it.

## 06 Rules, contract and docs {#p-06}
The lock stays on `l3/`, and the rules now say a new fence is an L1 folder.

- `l0/l0-plan-pilot/references/editing-rules.md`: new row "L1 components, `l1/<name>/render` + `l1/route.py`: free; adding one is a folder plus a route line". The "new markdown construct" paragraph becomes: new fence → component + route line + `render.py components --write`. A change to tables, code, tabs, comments, serve or the engine API is still L3.
- `CONTRACT.md`: `contract: 2`. The fences table keeps the engine fences (code, before/after, pseudo) and points to `docs/COMPONENTS_AVAILABLE.md` for routed fences. New sections: Engine API (the `render` note's table) and table diff cells. Each component's `VERSION` shows in COMPONENTS_AVAILABLE.md.
- `.claude-plugin/plugin.json` skills: `./l1/` becomes `./l1/flow/` and `./l1/erd/`. `draw/SKILL.md` keeps `name: l1-flow-svg` / `l1-erd-svg`, so skill names don't change.
- `scripts/render_lock.py`: confirm it locks `l3/` only, so `l1/` edits don't prompt.
- Docs: `docs/levels/l1/l1-flow-svg/l1-flow-svg.md` and `l1-erd-svg.md` for the new paths; new `docs/levels/l1/l1-components.md` covers `route.py`, the component shape and adding one. `.cursor/BUGBOT.md`'s doc rule covers `l1/<name>/` too.
- Tests: the L3 goldens stay the page-level check. A new root `tests/test_l1_route.py` checks that every route loads, exports `FENCE`/`VERSION`/`COMPONENT`/`check`/`render`, that its assets exist, and that COMPONENTS_AVAILABLE.md is current.

## Files {#p-files}
Every path the work touches, in the plugin repo unless marked.

```files
l1/route.py
- new: ROUTES, load_all(), deps()
l1/flow/draw/ (git mv l1/l1-flow-svg)
- flow.py: one figure; views removed; old specs fail with the migrate pointer
- SKILL.md, examples/*.json: no before/after
l1/erd/draw/ (git mv l1/l1-erd-svg)
- path move only
l1/{flow,erd,testflow,files,question,challenge,ledger,html-block}/render/component.py
- new: the code moved out of render.py, one per fence
l1/html-block/render/component.py
- linked .html file, check for unclosed tags and inline styles, page.deps
l1/filetree/render/component.py, assets/filetree.css
- new fence
l3/l3-plan-render/scripts/render.py
- ROUTES instead of FENCES, generic notes/group, page.use + assets, engine API on Page, table diff cells, page.deps
l3/l3-plan-render/scripts/serve.py
- stale(): route.deps() + linked files
l3/l3-plan-render/CONTRACT.md
- contract 2, engine fences only, Engine API, diff cells
l3/l3-plan-render/tests/ (fixtures, golden, test_render.py)
- simple fixture migrated; goldens regenerated in the single-view step
scripts/migrate_flow_views.py
- new: one-shot spec + contract migration
.claude-plugin/plugin.json
- skills paths for l1/flow, l1/erd
l2/l2-router/SKILL.md, references/sections.md, references/examples/checkout-verification/
- render-contract 2, one-figure flows, notes by state, filetree, diff-cell tables, worked example
l2/l2-adapter-simple-code-change/SKILL.md
- one-figure flow line
l0/l0-plan-pilot/references/editing-rules.md
- L1 components row, new-fence rule
docs/levels/l1/l1-components.md, l1-flow-svg/l1-flow-svg.md, l1-erd-svg/l1-erd-svg.md, docs/COMPONENTS_AVAILABLE.md
- new doc, path updates, regenerated list
tests/test_l1_route.py
- new
~/github/claude-plans (separate repo)
- migrate_flow_views.py --write over the 7 plans + contract bump
```

## Landing order {#p-order}
The engine changes once, and everything after it is L1 or L2.

1. You land `feat/interview-flow` first, with your uncommitted `plan.css`, `plan.js`, `serve.py` and goldens. Then branch `feat/l1-components` from it.
2. **Extract (the major render change, committed by you through husky).** Add `route.py` and the component folders, and make the engine generic: engine API, `page.deps`, assets, table diff cells, serve deps. flow keeps its views in this step, so the goldens must stay byte-identical.
3. **One figure (L1).** `flow.py` single view, then the migration script over the examples and fixture, the contract 2 bump, and regenerated goldens. This step touches `tests/` and the contract under `l3/`, so it needs a second husky reason.
4. **New components (L1 only).** `filetree` and the linked `html-block`, with `git diff --stat l3/` empty.
5. **L2 + docs**, then run the migration in `~/github/claude-plans` and rewrite the checkout plan on `filetree` and diff cells as the proof.

## Verify {#p-verify}
- [ ] Step 2: `python3 -m unittest discover -s l3/l3-plan-render/tests -t l3/l3-plan-render/tests` passes with goldens unchanged.
- [ ] `render.py` names no fence word: `grep -nE '"(flow|erd|testflow|question|challenge|files|ledger|html-block)"' l3/l3-plan-render/scripts/render.py` finds nothing.
- [ ] Step 4 lands with `git diff --stat main -- l3/` showing only steps 2–3.
- [ ] Each flow on the checkout plan opens its own figure in Enlarge, with node notes in the side panel.
- [ ] After migration, `render.py check` is clean on all 24 claude-plans plans, and removed items draw grey dashed.
- [ ] Saving a linked `files-tree.html` rebuilds the served page. An inline `style=` gives a check warning.
- [ ] `/plugin` still lists `claude-plan-pilot:l1-flow-svg` and `l1-erd-svg`.
- [ ] `python3 -m unittest discover -s tests` passes (route test included).
- [ ] The checkout plan on `filetree` + diff cells is measurably smaller: compare `wc -c` before and after.

## Not in this plan {#p-out}
Left for later, each its own change.

- A YAML or compact JSON flow spec (a modest token saving).
- Comments inside a linked `.html` (`data-src="file.html:line"` stamps, a `plan.js` change), or dropping comments.
- Splitting `plan.css`/`plan.js` per component: cards, ledgers and answer saving stay in the engine.
