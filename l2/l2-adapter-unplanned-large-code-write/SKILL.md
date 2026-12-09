---
name: l2-adapter-unplanned-large-code-write
description: claude-plan-pilot L2 adapter for greenfield or large work whose design is still open (a new endpoint, service, job, pipeline or table, over the size threshold). Interviews the user one question at a time on the served page, records each answer as a decision in a Decisions tab, then writes the flow-first plan section by section. Picked by l2-router; loads l2-router first.
---

# l2-adapter-unplanned-large-code-write

Load **l2-router** first (workflow, rules, CONTRACT.md, section writing, handoff). Start from
`template.md` beside this file; front matter `type: l2-adapter-unplanned-large-code-write`,
`tabs: decisions, plan`. The page is already served (l0 starts `serve.py` before handing over),
so the first question has a page to land on.

**Picked for:** work over the size threshold whose details aren't settled in the conversation,
or when the user answers "interview" to "interview or write?".

## Interview loop

The `# Decisions` tab is written alone, one question per turn, until decisions are done.

1. **Handoff Context.** Write the dirs and files from the router's survey into the handoff file
   (l2-router `references/handoff.md`), `stage: decisions (q1)`.
2. **Open points.** Keep a list of what the user must decide before the plan can be drawn.
   Claude decides how many questions; one per turn, most consequential first.
3. **Write the `qN` fold** in `# Decisions` (`references/sections.md`, Decisions):
   `## qN <the question> {#d-qN}`, a one-line gist, 0..n context fences, then the
   `question qN` fence. Pick the context by what the user needs to decide, not by habit:
   - none when the gist says it all;
   - `before`/`after` and numbered steps when the choice touches few lines;
   - a `flow` when it changes the path through the code;
   - an `erd` for a table or column choice;
   - `filetree` when where the code lives is the question.
   Little prose: the fences carry it.
4. **check + build** (l2-router steps 3–4); the served page reloads.
5. **Arm the watcher** with Bash `run_in_background` (timeout up to 7200000 ms), path to the
   plan's state file. It costs nothing while it waits and wakes you once:
   ```bash
   LAST=''   # the q4 `sent` you already handled; '' the first time
   until jq -e --arg last "$LAST" '(.answers.q4.sent // "") as $s | $s != "" and $s != $last' \
     DIR/plan.state.json >/dev/null 2>&1; do sleep 1; done
   ```
   It fires when the user presses Enter (or clicks the red "Press Enter to respond" button,
   which turns green), never mid-typing; any later edit clears `sent`. A note asking a
   question gets an answer in chat (or a `review` on the card) and the watcher re-armed with
   `LAST` set. "next" in chat always works too; on timeout, wait for "next".
6. **On wake**, read the answer (`choice` + `note`) from the state file. A note with no
   `choice` is a question back to you: answer it, then re-arm.
   - **Explicit costs to weigh?** Only when the answer trades named costs against each other
     (a data migration vs a file of code), add one `challenge cN` fence (same number) to the
     same fold under the question, rebuild, and re-arm the watcher on
     `.challenges.cN.sent` the same way (its reply box has the same button). At most one per question:
     after the user replies, the choice stands. Generic "have you considered" pushback is not
     raised here.
   - **Decide.** Rewrite only the heading: `## q4 Where does the retry live? {#d-q4}` →
     `## D4 Retry in the worker loop {#d-q4}`. Fences and the answered card stay. If the
     question needed a deeper read, append those files to the handoff Context. Move the stage
     line to the next question (`stage: decisions (q5)`).
7. **Done?** When the open-points list is empty, ask in chat "decisions done, ready to write?"
   The user can end early at any point; leftover points become `question` cards in an
   `# Open questions` tab.

Then write the plan with **l2-adapter-pre-determined-plan-write**'s section recipe, one section
per turn (l2-router, Section writing), replacing the template's one-line `# Plan` placeholder
(it keeps `render.py check` passing while the tab is empty). A section that would contradict a `Dn` reopens it as a new
`qN` here first.

## Worked example

````markdown
## q4 Where does the retry live? {#d-q4}
The worker or the queue: one changes the flow, the other the infra.
```flow
{ "id": "q4-retry", … }
```
```question q4
title: Retry in the worker or via SQS redrive?
context: Worker keeps it in code; redrive needs a DLQ + alarm.
- worker* Worker loop — one file, no infra
- redrive SQS redrive — CDK change, no code
```
````
