---
title: l0-plan-pilot
contract: 1
doc: skill
skill: l0/l0-plan-pilot
status: landed
summary: Routes a planning request to an L2 adapter, writes under plans_root, builds and serves the page, and owns the editing rules.
---
## Routing {#routing .open}
Fix → simple, new code → large, anything else → the router alone.

| request | adapter |
|---|---|
| fix or change to existing code | `l2-adapter-simple-code-change` |
| new endpoint, service, job, table | `l2-adapter-large-code-write` |
| anything else | `l2-router` alone |

## Destination {#dest}
Asks for the feature and plan name first, then writes `${plans_root}/<feature>/<plan>/plan.md` (default root `~/github/claude-plans`). One folder per plan: `index.html` and `plan.state.json` sit beside it.

Plans that change this plugin's own skills go to `docs/levels/lN/<skill>/<skill>-update-<slug>.md` instead.

## Serve {#serve}
After `render.py` passes, `serve.py start DIR` runs directly (no subagent) and the URL goes to the user.

## Editing rules {#editing}
`references/editing-rules.md`: who may edit which level. L3 only on a "major render change"; the husky lock asks the user for a reason on any `l3/` commit and blocks contract drift. It doesn't require an L2 change.
