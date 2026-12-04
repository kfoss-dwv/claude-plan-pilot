---
title: l0-plan-pilot
contract: 1
doc: skill
skill: l0/l0-plan-pilot
status: landed
summary: The auto-trigger for plans and visuals. Routes to a level, names and serves the plan before l2-router writes it, serves one-off visual pages, resumes plans, and owns the editing rules.
---
## Triggering {#trigger .open}
The description claims planning and any turn where a flow, schema or multi-file before/after beats prose, without "plan-pilot" being said. html-plan, flow-svg and erd-svg load only when named.

## Routing {#routing}
Visual only? → visual page. Otherwise: new plan → name, serve, hand to `l2-router` (it picks the adapter); existing plan → comments; "resume plan X" → handoff; plugin change → editing rules.

## Visual pages {#visual}
Claude judges page vs chat: a path through code, a schema, or a before/after over > 1 file or ~10 lines gets a page. Untabbed `plan.md` in `$CLAUDE_JOB_DIR/tmp/visuals/<slug>/` (else `mktemp -d`), served, URL copied. No naming question.

## Destination {#dest}
Asks for the feature and plan name first, then writes `${plans_root}/<feature>/<plan>/plan.md` (default root `~/github/claude-plans`). One folder per plan: `index.html` and `plan.state.json` sit beside it.

Plans that change this plugin's own skills go to `docs/levels/lN/<skill>/<skill>-update-<slug>.md` instead.

## Serve {#serve}
`serve.py start DIR` runs right after naming, before anything is written, so the first interview question has a page. When the plan is done the URL goes to the clipboard (`pbcopy`, skipped where missing).

## Resume {#resume}
"resume plan X": reads the handoff Context, the plan and its state, restarts `serve.py` (a no-op if live), then re-arms the watcher or waits for "next" (l2-router `references/handoff.md`).

## Editing rules {#editing}
`references/editing-rules.md`: who may edit which level. L3 only on a "major render change"; the husky lock asks the user for a reason on any `l3/` commit and blocks contract drift. It doesn't require an L2 change.
