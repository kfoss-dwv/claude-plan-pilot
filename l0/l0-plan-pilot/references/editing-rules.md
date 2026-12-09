# Who may edit which level

| level | skills                                        | edits                                   |
|-------|-----------------------------------------------|-----------------------------------------|
| L1    | l1-flow-svg, l1-erd-svg (`l1/<name>/draw`)    | free; spec stays backward-compatible    |
| L1    | components, `l1/<name>/render` + `l1/route.py`| free; adding one is a folder plus a     |
|       |                                               | route line                              |
| L2    | l2-adapter-simple-code-change,                | free                                    |
|       | l2-adapter-unplanned-large-code-write,        |                                         |
|       | l2-adapter-pre-determined-plan-write          |                                         |
| L2    | l2-router                                | free; must match render-contract        |
| L3    | l3-plan-render                                | only for a "major render change":       |
|       |                                               | husky asks you for a reason before the  |
|       |                                               | commit lands                            |

- A new plan type is a new adapter dir under `l2/` (SKILL.md + template.md, ~60 lines) that
  uses existing components. Add it to l2-router's size-and-route list. Nothing else changes.
- A new fence is a new L1 component: a folder `l1/<name>/render/` holding `component.py`
  (`FENCE`, `VERSION`, `ASSETS`, `COMPONENT`, `check`, `render`; it may call only the Engine
  API in CONTRACT.md) and its assets, one line in `l1/route.py`, then
  `render.py components --write`. No L3 edit. Bump the component's `VERSION` when an old
  fence would render differently.
- A change to tables, code blocks, tabs, folds, comments, serve or the Engine API itself is
  still L3: a CONTRACT.md entry, a `contract:` bump in CONTRACT.md and `render-contract:` in
  l2-router, then `render.py components --write`.
- Refuse an L3 edit unless the user said "major render change" (or plainly asked to change
  the renderer). Even then the commit is the user's: `.husky/pre-commit` asks for a reason
  on their terminal, so a commit you run that touches `l3/` fails by design.
- Every change to `lN/<skill>/` (or `l1/<name>/`) updates `docs/levels/lN/<skill>/<skill>.md`
  (components: `docs/levels/l1/l1-components.md`) in the same PR
  (Bugbot enforces it). Plan the change first as `<skill>-update-<slug>.md` there.
- Run `python3 -m unittest discover -s l3/l3-plan-render/tests -t l3/l3-plan-render/tests` and
  `python3 -m unittest discover -s tests` before calling a change done.
