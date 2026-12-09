---
title: l1-flow-svg
contract: 2
doc: skill
skill: l1/flow/draw
status: landed
summary: Logic flowcharts from a JSON spec: shapes, change colours by state, containers. One spec draws one figure. In a plan, a flow fence is the embed (its wrapper is the `flow` component, l1-components.md).
---
## Spec {#spec .open}
Nodes, edges, optional containers and groups. Full reference in `l1/flow/draw/SKILL.md`.

Change is shown on the one figure by `state` (`new`, `changed`, `removed`, `bug`, `focus`, `warn`), set by the writer. The two-view format (`"only"`, `"views"`, per-view `state` / `label` / `sub` / `desc` dicts, `--view`) is gone: flow.py refuses it and points to `scripts/migrate_flow_views.py`, which rewrites a spec into what the old diff view drew.

## Layout {#layout}
The skill lives at `l1/flow/draw/` (was `l1/l1-flow-svg/`): `SKILL.md` keeps `name: l1-flow-svg`, with `scripts/flow.py`, `assets/flow.css` and `examples/`. `flow.figure(spec)` returns `(svg, <figure>)`; the `flow` and `testflow` components call it.

## Tags {#tags}
Every node `<g>` carries `data-node="<id>"`, every edge `data-edge="from>to"`; render.py adds `data-md` so chart clicks map to plan.md lines.
