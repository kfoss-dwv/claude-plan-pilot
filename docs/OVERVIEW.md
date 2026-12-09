---
title: plan-pilot overview
contract: 2
doc: overview
summary: Four levels. L0 routes and serves, L2 sizes the change and writes plan.md, L3 renders and serves it, L1 draws the figures. Claude only ever writes markdown.
chips: 8 skills | 4 levels | stdlib python
---
# Flow

## Level and script flow {#levels .open}
L0 names and serves the plan, L2 sizes it and writes `plan.md`, L3 renders and serves it, L1 draws the figures.

`l0-plan-pilot` names the plan and starts `serve.py`; `l2-router` surveys the code, sizes the change and picks an adapter (simple-code-change for ≤ ~30 lines and ≤ 3 files; above that unplanned-large-code-write, which interviews first, or pre-determined-plan-write when the details are already agreed). The adapter adds its section recipe and `l2-router` the shared rules. Together they write `plan.md` and nothing else. `render.py` converts it 1:1, calling the l1 scripts for figure fences; `serve.py` claims a port and collects answers and comments into `plan.state.json`.

```flow
{
  "id": "levels",
  "title": "claude-plan-pilot levels",
  "caption": "Claude writes only plan.md; the HTML is generated output.",
  "containers": [
    { "id": "l0", "label": "L0 · orchestrate", "kind": "stage", "row": 0, "col": 0 },
    { "id": "l2", "label": "L2 · write", "kind": "stage", "row": 0, "col": 1 },
    { "id": "l3", "label": "L3 · render (locked)", "kind": "stage", "row": 0, "col": 2 },
    { "id": "l1", "label": "L1 · components", "kind": "stage", "row": 0, "col": 3 }
  ],
  "nodes": [
    { "id": "ask", "container": "l0", "shape": "start", "name": "plan this" },
    { "id": "route", "container": "l2", "shape": "decision", "name": "Size?", "sub": "after the survey" },
    { "id": "adapter", "container": "l2", "name": "adapter recipe", "sub": "simple / unplanned / pre-determined" },
    { "id": "router", "container": "l2", "name": "l2-router", "sub": "shared rules" },
    { "id": "md", "container": "l2", "shape": "store", "name": "plan.md" },
    { "id": "render", "container": "l3", "name": "render.py", "sub": "check + build" },
    { "id": "srv", "container": "l3", "shape": "call", "name": "serve.py start" },
    { "id": "state", "container": "l3", "shape": "store", "name": "plan.state.json" },
    { "id": "serve", "container": "l3", "shape": "stop", "name": "URL to the user", "outcome": "ok" },
    { "id": "routes", "container": "l1", "shape": "decision", "name": "route.py", "sub": "fence word → component" },
    { "id": "comp", "container": "l1", "name": "<name>/render", "sub": "check + render + assets" },
    { "id": "flowpy", "container": "l1", "name": "flow.py / erd.py", "sub": "SVG + data-node" }
  ],
  "edges": [
    { "from": "ask", "to": "route" },
    { "from": "route", "to": "adapter" },
    { "from": "adapter", "to": "router" },
    { "from": "router", "to": "md" },
    { "from": "md", "to": "render" },
    { "from": "render", "to": "routes", "label": "routed fences" },
    { "from": "routes", "to": "comp" },
    { "from": "comp", "to": "flowpy", "label": "flow · erd · testflow" },
    { "from": "render", "to": "srv" },
    { "from": "srv", "to": "state", "label": "answers · comments" },
    { "from": "srv", "to": "serve" }
  ]
}
```

# Files

## Repo layout {#tree .open}
Each level is a folder. A skill's name is its SKILL.md `name:` (`l1/flow/draw/` is `l1-flow-svg`); other skill folders carry their level prefix too.

```text
claude-plan-pilot/
├── README.md                       level map, install, editing rules, fork guide
├── .claude-plugin/
│   ├── plugin.json                 name, version, skills paths, userConfig
│   └── marketplace.json            the repo is its own marketplace
├── package.json  .husky/           husky: pre-commit render lock, commit-msg trailer
├── scripts/render_lock.py          any change under l3/ needs a reason on the tty; contract drift is blocked
├── tests/test_render_lock.py       T5
├── tests/eval/                     the fixed eval prompt + runner + aggregate
├── .cursor/BUGBOT.md               docs must change with the code
├── docs/                           this folder (contract md)
├── l0/l0-plan-pilot/               SKILL.md, references/editing-rules.md
├── scripts/migrate_flow_views.py   one-shot: before/after flow specs -> one figure, contract 1 -> 2
├── tests/test_l1_route.py          every route loads and exports its contract; COMPONENTS_AVAILABLE is current
├── l1/route.py                     fence word -> l1/<name>/render, draw script, notes/group flags; deps()
├── l1/flow/draw/  l1/erd/draw/     the l1-flow-svg / l1-erd-svg skills: SKILL.md, scripts/, assets/, examples/
├── l1/<name>/render/               component.py (+ assets/) per fence: flow erd testflow files filetree
│                                   question challenge ledger html-block
├── l2/l2-router/          SKILL.md (render-contract: 2), references/{sections,comments,handoff}.md
├── l2/l2-adapter-simple-code-change/       SKILL.md, template.md
├── l2/l2-adapter-unplanned-large-code-write/  SKILL.md, template.md
├── l2/l2-adapter-pre-determined-plan-write/   SKILL.md, template.md
└── l3/l3-plan-render/              SKILL.md, CONTRACT.md, scripts/{render,serve}.py + _vendor/,
                                    assets/plan.{css,js}, tests/ (fixtures, golden, T1-T4, I1-I4, fidelity.py)
```

## Outside the repo {#outside}
Runtime state lives outside the plugin, because an installed copy is replaced on update.

```text
~/.claude/settings.json             pluginConfigs: plans_root
~/.claude-plan-pilot/ports.json     live servers: port -> pid, plan
${plans_root}/<feature>/<plan>/
    plan.md  index.html  plan.state.json  HANDOFF.md
$CLAUDE_JOB_DIR/tmp/visuals/<slug>/   one-off visual pages (throwaway)
```
