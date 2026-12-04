# The handoff file

What `plan.md` can't hold: which files to read, where the work stands, and (only on request) a
short brief. It lets a new session pick a plan up without the user re-explaining it.

## Name and place

Beside `plan.md`, both large adapters: `HANDOFF.md` inside a plan folder, or
`<plan>.handoff.md` beside a named `.md` (plugin plans under `docs/levels/`). Under `docs/` it
needs minimal front matter, because every doc there must pass `render.py check`:

```markdown
---
title: <plan> handoff
contract: 1
doc: update
skill: lN/<skill>
status: planned
summary: Handoff for <plan>.md.
---
```

## What it holds

```markdown
## Context
- `services/shop/cart/` (dir)
- `services/shop/cart/saved.go`, `pricing/quote.go`

stage: decisions (q5)
```

- **Context**: the dirs and files a new session reads first. Written at the survey; appended
  whenever a question or section needed a deeper read. Paths only, no notes.
- **Stage line**: one line at the bottom, moved as the work moves:
  `stage: decisions (q5)`, `stage: writing (Files)`, `stage: done`.
- **Handoff prompt**: only when the user says "handoff". A `## Handoff prompt` section of a
  few lines: where we are, what's next. Never plan content (that is in `plan.md`).

## Resume ("resume plan X")

l0-plan-pilot owns the route; this is what it does with the file.

1. Find the plan folder (under `plans_root`, or `docs/levels/` for a plugin plan). "resume"
   alone works when exactly one plan has a stage other than `done`.
2. Read only the Context files, the plan and its state file.
3. Handoff prompt present → take it as the brief. Otherwise infer: the stage line names the
   phase; `plan.state.json` says which `qN` has a `choice` and which comments are `open`.
   Answered questions whose heading isn't yet `## Dn` are finished first.
4. `serve.py start DIR` (it says "already serving" when the old server is still up).
5. Stage `decisions` → re-arm the watcher on the open `qN` (unplanned adapter, step 5).
   Stage `writing` → wait for "next" (l2-router, Section writing).
