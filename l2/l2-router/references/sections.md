# What goes in each tab

Density: with every fold closed, a tab reads in about one screen. Gists are one or two
lines a skimmer can stop at.

## Header (front matter)
- `eyebrow`: `repo · service · TICKET · yyyy-mm-dd`.
- `h1`: the problem or goal as one sentence. `title`: 2–4 words.
- `summary`: problem, fix, and the one thing the user must decide (2–3 sentences).
- `chips`: scope facts that matter (service, account/region, phase, migration); first is highlighted.

## Plan (`# Plan`, required)
1. `## Context` fold: today's behaviour, the problem, the constraint; real code in a
   `before` fence; a prod error as `> [!bug]`.
2. The diagram (`flow` for logic, endpoints, pipelines, infra; `erd` for schema). One
   paragraph above it that reads the diagram; a `"caption"` that names the colours used.
   One figure per fence: draw today's flow with the change on it (`new`, `changed`,
   `removed`). Never a Today figure and a Proposed figure.
   A flow is the backbone the rest of the plan hangs on: give the nodes a reader would get
   stuck on a note (see Flow node notes below).
3. A ledger fold when money, rates or dates are involved.
4. Numbered work folds `## 01 …`, in landing order: the code (a `before`/`after` pair for
   a change, `pseudo-<lang>` for new logic). Every path the work touches goes in one
   `## Files {#p-files}` fold: one `filetree <root>` fence, a line per file
   (`A|M|D path — reason`, indented detail lines under it, `… dir` for "other files
   unchanged"). With a flow, the logic lives on the flow and its node notes, and a work fold
   holds only what no node holds (see Flow node notes). Old plans' `files` fences still render.
5. `## Verify`: a `- [ ]` check list of what proves it works, and where.

## Flow node notes (Plan tab)
A box holds a name and a sub-line or two. When that hides how the step works (a store call
with conditions, a decision whose inputs come from somewhere else, a name that means nothing
yet), write `### <node id>` right after the flow fence, to the end of the fold. The note stays
hidden on the page; in Enlarge, a dot marks the node and clicking it opens the note in the
side panel, as on a test flow.

- **Extend the flow first.** If a box is really two calls, or hides a branch, split it into
  its real nodes on the main chart. A note explains one node; it never stands in for missing
  boxes. A separate sub-flow only when a node holds a whole process of its own, which is rare.
- **Selective.** Only the nodes a reader would stop at. Most nodes need none. Never add a
  note just to give code a home: code that only restates its box is dropped.
- **English, then code.** Two short paragraphs: what the step is and what its names mean,
  what it reads and writes, when each exit is taken. Then the code for this node only,
  by its state: `new` → `pseudo-<lang>` (real code if it exists); `changed` → a
  `before`/`after` pair; unchanged → one block of today's code with its locator, unmarked.
  A table (input state → exit → tests, or callers) when several states fan out.
- **Each note stands alone.** It must read without opening any other node. When the node
  uses a value another step produced, start the code with the call that produced it, then a
  comment holding an example value (a concrete row, request or response), carry that example
  through the lines below, and mark the exit it takes (`// ← this row`). Repeat only the one
  line that produces the input (the call and its result), never that call's body; the
  producing node's own note holds the body.
- **Stop nodes: a note only when the box can't hold the response.** When the response has
  more than the box shows (headers, extra fields, a message, how a value is computed), the
  note carries the status and full body. When the box shows it all (`202 {retry_after_seconds:30}`),
  no note. Why an exit is taken belongs to the step that branches to it, not to the stop.
  A table of exits restates the stop nodes; leave it out.
- **Say it once.** The flow and its notes hold the logic and the responses. Elsewhere on the
  Plan tab keep only what no node holds: wiring, infra/CDK, schema, rollout, cross-cutting
  refactors. Every changed path goes in one `## Files {#p-files}` fold (a `filetree` fence,
  one line per file) instead of a fence per fold, so a work fold left holding only its
  files is deleted. A fold whose content is all on the flow is deleted, never kept as a
  pointer. Renumber the remaining work folds `01…` in landing order. A fold may name a node
  where it needs to (`the reserveScoped note`), but no gist or line exists only to point at
  the chart. Context paragraphs, tables and bullets that restate a box are cut too.
- Splitting can make two paths reach one stop; give each its own stop node when the meaning
  differs (a 200 that won a race is not the plain 200).

Worked before/after: `examples/flow-node-notes/` beside this file (`before.md`, `after.md`,
each renders on its own). A whole plan on these rules (one flow with its change by state,
notes by state, a `filetree`, a test matrix in diff cells):
`examples/checkout-verification/plan.md`.

## Decisions (`# Decisions`, unplanned adapter only)
The first tab (`tabs: decisions, plan`), written one question per turn before any Plan section.

- **One fold per question:** `## qN <the question> {#d-qN}`, a one-line gist, 0..n context
  fences (`flow`, `before`/`after`, `erd`, `files`), then the `question qN` fence last.
  Claude picks the fences by what the decision needs; prose stays to the gist.
- **Answered → heading rewrite only:** `## qN <the question> {#d-qN}` becomes
  `## Dn <the decision> {#d-qN}` (same number, same id). Fences and the answered card stay.
- **A cost trade gets one challenge:** a `challenge cN` fence in the same fold, under the
  question, only when the answer weighs explicit costs. Never more than one per question.
- A section that breaks a `Dn` reopens it as a new `qN` fold here, never a quiet workaround.

## Open questions (`# Open questions`, opt-in)
3–10 `question` fences ordered by how much hangs on each: `title:` is the question itself,
`context:` says why it matters and what each option costs, options carry a one-line
consequence, one marked `*` when you recommend it. No options = free text. With nothing
open, keep the tab with one line: "Nothing open."

## Testing (`# Testing`, optional)
Optional `flow` of what the tests cover (stages as containers, each test a node), then a
`## Tests` fold with a table: id · covers · call/setup · expect (ids `T1…` in run order).
End with "Not covered:" and what watches those paths instead.

A matrix (cases × hosts, cases × versions) is a GFM table with diff cells: a cell starting
`+ ` is new (blue), `~ ` changed (dashed blue), `- ` removed (grey, struck), `! ` a bug (red);
the marker is stripped. Notes go under the table, never in cells. An `html-block` only for
what a table can't hold, styled with classes, never `style=`.

When the Plan tab has a `flow` of the endpoint, add a `## <Name> flow coverage` fold per flow
with a `testflow <flow id>` fence: one `T20 cool` line per test that runs that flow, naming
the stop node it ends on (`via a,b` only when check says two paths reach it; a path that every
other one detours from needs none, so only the test taking the detour names it). It redraws the
flow with every step no test reaches marked, and reads each test's details from the table
row, so don't repeat them. Tests that chain endpoints stay off it. `### <node id>` sections
after the fence hold notes for that step. Above a `---` line (blank line before it) is context
shown before the tests: the input the rows vary, the causes they cover. Below it is what the
rows assert or leave out. A test's planned code goes in its end node's note as a fence naming
its id (```` ```ts test/x.test.ts T20 ````), written against the repo's real test helpers; it
opens under that test's card.

## Related table rows (any tab)
When rows in one table feed rows in another (alarms into a composite, steps into a stage),
end the header of the column holding each row's id with ` #` (`Alarm #`) and the column
listing the ids it uses with ` >` (`Alarms >`). Ids are code spans. Clicking a row then lights
its related rows. Every linked id needs a `#` row, or check fails (CONTRACT.md: table relations).

## Challenging the design (`# Challenging the design`, only on request)
`challenge c1` fences, most severe first: the claim as `title:`, the argument grounded in
code or the plan, and the alternative it points to.
