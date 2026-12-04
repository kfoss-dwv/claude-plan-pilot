---
name: l0-plan-pilot
description: claude-plan-pilot L0. Plans and visuals as served HTML pages written from a short plan.md: flowcharts, ERDs, before/after diffs, answer cards, comments. Use whenever planning, specing or scoping work (feature, fix, endpoint, schema, infra) without the user naming plan-pilot, and on any turn where a flow, schema diagram or multi-file before/after would make a point clearer than prose, including mid-debug or while an idea is still being discussed (a one-off visual page that doesn't start a plan). Also: "plan-pilot", resuming a plan, reviewing its answers or comments, changing this plugin. Not for a Confluence design doc (design-doc-style) or a one-file snippet (a chat code block).
---

# l0-plan-pilot

Routes the request to a level, names and serves the plan, then hands over to l2-router.
Levels: L1 draw (`l1-flow-svg`, `l1-erd-svg`) · L2 write (`l2-router` + adapters) ·
L3 render (`l3-plan-render`, locked).

```bash
SERVE="python3 ${CLAUDE_PLUGIN_ROOT}/l3/l3-plan-render/scripts/serve.py"
```

## Visual only?

Check this first. A page when the point is a path through code, a schema, or a before/after
over more than one file or ~10 lines; one small snippet stays a chat code block. Don't ask
first. While the user is still exploring an idea, the visual sits beside the chat answer and
doesn't start a plan.

1. **Folder.** No naming question: `$CLAUDE_JOB_DIR/tmp/visuals/<slug>/` when
   `$CLAUDE_JOB_DIR` is set, else `mktemp -d`. It is throwaway.
2. **Write** an untabbed `plan.md` there: front matter `title`, `contract: 1`, `h1`, no
   `tabs`, then the `flow` / `erd` / `before`-`after` fences (load l1-flow-svg or l1-erd-svg
   for the spec). `render.py check`, then build.
3. **Serve and copy:** `$SERVE start DIR`, then the URL to the clipboard (below). Answer in
   chat as usual, with the URL.

## New plan

1. **Feature and plan name.** Before creating any folder, ask the user in one question which
   feature the plan belongs to and what to call the plan. For the feature, offer the existing
   folders under `${user_config.plans_root}` (fall back to `~/github/claude-plans` if the
   placeholder shows literally) plus a new kebab name you suggest; for the plan, suggest a
   short kebab name. Skip whichever one the request already names.
2. **Destination.** `<plans_root>/<feature>/<plan>/plan.md`: one folder per plan, because
   the page writes `index.html` and `plan.state.json` beside `plan.md`. Never overwrite an
   existing plan folder unless asked. Exception: a plan to change a skill in this plugin goes to
   `docs/levels/lN/<skill>/<skill>-update-<slug>.md` in the plugin repo.
3. **Serve now.** Create the folder and run `$SERVE start DIR` before anything is written, so
   the first question has a page: the page appears on the first build. Give the user the URL.
4. **Hand to l2-router.** Load it with the folder path; it surveys, sizes the change and picks
   the adapter. Don't pick one here.
5. **Plan done.** When l2-router hands back after the last section, copy the page URL
   (below) and give the user the URL and the `plan.md` path. Stop there; don't commit. The
   page is not approval to build.

Copy a URL: `command -v pbcopy >/dev/null && printf %s "$URL" | pbcopy`; skip it silently
where `pbcopy` is missing.

## Resume plan

"resume plan X" (or "resume" with exactly one plan in progress): load l2-router and follow its
`references/handoff.md`, Resume: find the folder, read the handoff Context, the plan and its
state, take the brief or infer from the stage line, `$SERVE start DIR` (a no-op when it is
still running), then re-arm the watcher on the open `qN` or wait for "next".

## Existing plan

"Review my answers / comments", "I answered on the page", or pasted copy text: load
l2-router and follow `references/comments.md` there, rebuild, and reply in chat with
one line per change.

## Changing this plugin

Any request to change how plans are drawn, written or rendered: read
`references/editing-rules.md` first and follow it. L3 (`l3/l3-plan-render`) changes only for an
explicit "major render change".
