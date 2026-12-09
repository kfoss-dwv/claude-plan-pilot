---
name: l2-router
description: claude-plan-pilot L2 router. Surveys the code, sizes the change and picks the L2 adapter (l2-adapter-simple-code-change, l2-adapter-unplanned-large-code-write, l2-adapter-pre-determined-plan-write) or writes alone for plans that fit none. Shared rules for writing a plan-pilot plan.md section by section (the only file Claude writes; l3-plan-render turns it into HTML), the handoff file, and answering questions, challenges and page comments on an existing plan.
---

# l2-router

render-contract: 2

You write one file, `plan.md`, in the contract-2 syntax of l3-plan-render:
`${CLAUDE_PLUGIN_ROOT}/l3/l3-plan-render/CONTRACT.md` (read it once per session; it is short).
Never write HTML, never preview figures on their own; `render.py` draws and checks them.
l0-plan-pilot hands you a named plan folder that is already served.

## Workflow

1. **Survey.** Read the real code, schema and infra the plan touches. Quote code from the
   file with its `path:line`; never paraphrase code from memory. Start the handoff file's
   Context with what you read (`references/handoff.md`).
2. **Size and route.** Say the route in one line, then load the adapter:
   - not a code change (runbook, investigation, comparison) → this router alone;
   - ≤ ~30 changed lines and ≤ 3 files → **l2-adapter-simple-code-change**, no question asked;
   - larger, details not agreed in this conversation → **l2-adapter-unplanned-large-code-write**;
   - larger, details already agreed in chat → ask "interview or write?": interview →
     unplanned, write → **l2-adapter-pre-determined-plan-write**.

   e.g. *"unplanned-large-code-write → shop/saved-carts (≈ 6 files). Question 1 is on the page."*
3. **Write `plan.md`** following the adapter's recipe and `references/sections.md`. Front
   matter: `title`, `contract: 2`, `type` (the adapter), `eyebrow`, `h1`, `summary`,
   `chips`, `tabs`. Every tab beyond Plan (and Decisions for unplanned) is opt-in: add
   `questions`, `testing`, `challenges` only when the user asks.
4. **Check:** `python3 ${CLAUDE_PLUGIN_ROOT}/l3/l3-plan-render/scripts/render.py check DIR/plan.md`.
   Fix every ERROR (they carry line numbers); fix flow warnings about edges through nodes.
5. **Build:** `python3 ${CLAUDE_PLUGIN_ROOT}/l3/l3-plan-render/scripts/render.py DIR/plan.md`.
   The served page reloads.
6. **Hand back** to l0-plan-pilot when the plan is done. This router never serves.

## Section writing

pre-determined, and unplanned once its decisions are done, write the plan one section per
turn, not in one go:

1. Next section in the adapter's recipe order: the flow (with its node notes) first, then
   Schema when tables change, the work folds, Files, Verify, then any opt-in tab. Context is
   not its own turn when there is a flow: the gist and node notes carry it.
2. While writing, if the section can't be drawn without contradicting a `Dn` (an extra call a
   decision didn't account for), stop: add a `qN` to `# Decisions` with the conflict as its
   context and run it through the unplanned interview loop. Write the section after the answer.
3. check + build, move the handoff stage line (`stage: writing (Files)`), and wait for "next"
   in chat. No watcher here.
4. On "next": read every `status: open` comment in the state file, edit `plan.md` or not,
   reply on each (`references/comments.md`), rebuild once. A comment that needs the user's
   call is answered in chat and the loop waits; otherwise go on to the next section.

After the last section, hand back to l0 (it copies the page URL).

## Handoff

`references/handoff.md`: a `<plan>.handoff.md` beside `plan.md` for both large adapters.
Context (dirs + files) is appended at the survey and on any deep dive; one stage line at the
bottom moves with each question or section; a handoff prompt is written only when the user
asks ("handoff"). l0 resumes from it on "resume plan X".

## Rules that matter most

- **About a screen with folds closed.** Every H2 is a fold; its first paragraph is the
  gist (one or two lines). One line per change inside a fold, no essays.
- **Context first.** The first fold is today's behaviour, the problem, the constraint, with
  the real code (a `before` fence, `bug` when it is wrong).
- **Math as named steps** in `ledger` fences, one operation per row, worked values.
- **One colour meaning per page:** red = where the bug fires, blue = new, dashed blue =
  changed, amber = silent bad path, violet = what the user asked about, green = success.
- **Questions** only for what the user must decide: a recommended option (`*`) when you
  have one, context, and the cost of each choice. Ids `q1, q2 …` never change.
- Spend tokens on content, not syntax: the renderer does layout, line marking and colour.

## Existing plans

Read `references/comments.md` before touching `plan.state.json` (answers, challenge
replies, page comments). Edit `plan.md`, then rerun steps 4–5; an open served page reloads.

The page is not approval to build. Never implement until the user says go.
