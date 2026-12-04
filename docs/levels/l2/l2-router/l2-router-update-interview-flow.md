---
title: interview flow update
contract: 1
doc: update
skill: l2/l2-router
status: landed
summary: Large work gets an interview before the plan. l2-router sizes the change after its survey and picks the adapter; large-code-write splits into unplanned (interview → Decisions tab → sections) and pre-determined (today's adapter, renamed). Plans are written section by section with a handoff file for long sessions.
chips: L0 + L2 | 2 adapters (1 new, 1 renamed) | contract stays 1
tabs: decisions, plan
---
# Decisions

## D1 Two adapters replace large-code-write {#d-1}
`l2-adapter-unplanned-large-code-write` (interview → Decisions → sections) and `l2-adapter-pre-determined-plan-write` (today's large-code-write, renamed; details already agreed, smaller, still flow-first).

## D2 One size threshold {#d-2}
simple-code-change: ≤ ~30 changed lines and ≤ 3 files. Anything above is unplanned, or "interview or write?" when details are already agreed. No medium/large split.

## D3 l0 routes levels; l2-router picks adapters {#d-3}
l2-router surveys first, then sizes and routes, and says the route in one line. l0 keeps naming, destination and serving.

## D4 Claude decides question count and context {#d-4}
Each question fold carries 0..n context fences (`flow`, `before`/`after`, `erd`, `files`) before the `question` fence. Fewer lines changed → diffs and steps; larger → flows. Little prose.

## D5 One question at a time; watcher on answers {#d-5}
After writing a question, a background watch on `plan.state.json` wakes Claude when its `choice` lands. "next" in chat always works too.

## D6 Answered question → heading rewrite only {#d-6}
`## Dn <the decision>`; fences and the answered card stay.

## D7 Pushback only on weighed costs {#d-7}
A `challenge` in the fold only when there are explicit costs to trade (data migration vs a file of code). Generic challenges wait for a later final-pass tab (out of scope).

## D8 Claude calls the interview done {#d-8}
Tracks open points; asks "decisions done, ready to write?" when empty. Ken can end early; leftovers become Open questions cards.

## D9 Decisions first, then sections {#d-9}
Decisions tab written alone until done. Then the plan, one section at a time, flow first. Claude waits for "next" in chat between sections and handles page comments in one batch then (no watcher).

## D10 A section that breaks a decision reopens it {#d-10}
New question fold in the Decisions tab, never a quiet workaround.

## D11 Handoff file, rules in l2-router {#d-11}
Beside `plan.md`, both adapters. Context (dirs + files) appended at the survey and on deep dives; one stage line at the bottom; a full handoff prompt only when Ken asks. "resume plan X" → l0 reads it, the plan and its state, re-arms the watcher.

## D12 Every tab beyond Plan is opt-in {#d-12}
Both adapters (Decisions is the one tab unplanned always has). Alarms/metrics tabs: a separate change.

## D13 Copy the page URL when the plan is done {#d-13}
Last step after the final section: `pbcopy` the served page URL so Ken opens it from the terminal (skipped where `pbcopy` is missing). Drawn as a new node at the end of flow 3.

## D14 l0 starts serve.py right after naming the plan {#d-q14}
The interview needs a page before question 1; today l0 serves only after the whole plan is built.
```question q14
title: Who starts serve.py, and when?
context: Files assumes (a). (b) breaks l2-router's "never serves" rule.
- l0* l0, right after naming the plan — serve.py serves the folder; the page appears on the first build
- l2 l2-router, on its first build — keeps l0 untouched, router gains a serve step
```

## D15 plan-pilot is the only auto-trigger for plans and visuals {#d-15}
l0's description claims planning and any graph / flow / diff visual, no "plan-pilot" needed. html-plan, standalone flow-svg and erd-svg become call-by-name only.

## D16 One-off visuals are throwaway {#d-16}
Untabbed page in the session tmp dir: `$CLAUDE_JOB_DIR/tmp/visuals/<slug>/`, else a `mktemp -d` dir. No naming question; served, URL copied (D13).

## D17 Claude judges page vs chat {#d-17}
Page when the point is a path through code, a schema, or a before/after over > 1 file or ~10 lines; one small snippet stays a chat code block. No asking first; while Ken is exploring, the visual sits beside the chat answer and doesn't start a plan.

# Plan

## Triggering {#p-trigger .open}
The skill's description is the whole trigger: Claude reads every description each turn and calls the skill when it fits. Today l0's only fits when Ken asks for a plan-pilot page; the new one fits whenever a plan or visual would help.

```flow
{
 "id": "trigger",
 "caption": "Claude Code shows the model every skill's description; the model calls the skill when the description fits. Today l0's description only fits when Ken asks for a plan-pilot page; proposed, it also fits whenever Claude judges a visual or plan would help, on any turn.",
 "views": {
  "before": "Today",
  "after": "Proposed"
 },
 "containers": [
  {
   "id": "cc",
   "label": "Claude Code",
   "kind": "service",
   "row": 0,
   "col": 0
  },
  {
   "id": "md",
   "label": "Claude (any turn)",
   "kind": "service",
   "row": 0,
   "col": 1
  }
 ],
 "nodes": [
  {
   "id": "turn",
   "container": "cc",
   "shape": "start",
   "name": "Any turn",
   "sub": "Ken's message, or mid-task"
  },
  {
   "id": "slash",
   "container": "cc",
   "shape": "decision",
   "name": "/claude-plan-pilot:… typed?"
  },
  {
   "id": "direct",
   "container": "cc",
   "shape": "stop",
   "outcome": "ok",
   "name": "l0 loaded",
   "sub": "no judgement"
  },
  {
   "id": "list",
   "container": "cc",
   "shape": "action",
   "name": "Skill descriptions in context",
   "sub": "every installed skill, every turn"
  },
  {
   "id": "asked",
   "container": "md",
   "shape": "decision",
   "name": "Ken asked for it?",
   "state": {
    "before": "focus",
    "after": "changed"
   },
   "sub": {
    "before": "said plan-pilot + wants its page",
    "after": "plan, plan-pilot, or a visual"
   }
  },
  {
   "id": "helps",
   "container": "md",
   "shape": "decision",
   "name": "Would a visual or plan help?",
   "sub": "D17: flow, schema, multi-file diff",
   "only": "after"
  },
  {
   "id": "other",
   "container": "md",
   "shape": "decision",
   "name": "html-plan / flow-svg / erd-svg fit?",
   "sub": "competing descriptions",
   "state": "warn",
   "only": "before"
  },
  {
   "id": "otherskill",
   "container": "md",
   "shape": "stop",
   "name": "Other skill wins",
   "state": "warn",
   "only": "before"
  },
  {
   "id": "l0",
   "container": "md",
   "shape": "stop",
   "outcome": "ok",
   "name": "Skill(l0-plan-pilot)",
   "sub": {
    "before": "only when asked",
    "after": "→ routing flow"
   }
  },
  {
   "id": "chat",
   "container": "md",
   "shape": "stop",
   "name": "Answer in chat",
   "sub": {
    "before": "even when a chart would help",
    "after": "small snippet: code block"
   }
  }
 ],
 "edges": [
  {
   "from": "turn",
   "to": "slash"
  },
  {
   "from": "slash",
   "to": "list",
   "label": "no"
  },
  {
   "from": "slash",
   "to": "direct",
   "label": "yes"
  },
  {
   "from": "list",
   "to": "asked"
  },
  {
   "from": "asked",
   "to": "l0",
   "label": "yes"
  },
  {
   "from": "asked",
   "to": "other",
   "label": "no",
   "only": "before"
  },
  {
   "from": "other",
   "to": "chat",
   "label": "no",
   "only": "before"
  },
  {
   "from": "other",
   "to": "otherskill",
   "label": "yes",
   "only": "before"
  },
  {
   "from": "asked",
   "to": "helps",
   "label": "no",
   "only": "after"
  },
  {
   "from": "helps",
   "to": "l0",
   "label": "yes",
   "only": "after",
   "state": "new"
  },
  {
   "from": "helps",
   "to": "chat",
   "label": "no",
   "only": "after"
  }
 ]
}
```

### list
Claude Code puts every installed skill's `name` + `description` in context and the model decides, any turn, whether to call `Skill`. There is no other switch: no flag here blocks model use (`disable-model-invocation` is unset). Typing `/claude-plan-pilot:l0-plan-pilot` skips the judgement.

### asked
Today's description, the parts that keep it from firing on its own:

```text
Use when the user says "plan-pilot", "pilot plan", invokes claude-plan-pilot,
or asks to plan / spec / scope work and wants a plan-pilot page. …
Not for a design doc for team review, or an idea still being talked through.
```

### helps
Proposed description (l0/l0-plan-pilot/SKILL.md, D15):

```text
claude-plan-pilot L0. Plans and visuals as served HTML pages written from a short
plan.md: flowcharts, ERDs, before/after diffs, answer cards, comments. Use whenever
planning, specing or scoping work (feature, fix, endpoint, schema, infra) without
the user naming plan-pilot, and on any turn where a flow, schema diagram or
multi-file before/after would make a point clearer than prose, including mid-debug
or while an idea is still being discussed (a one-off visual page that doesn't
start a plan). Also: "plan-pilot", resuming a plan, reviewing its answers or
comments, changing this plugin. Not for a Confluence design doc
(design-doc-style) or a one-file snippet (a chat code block).
```

## Routing {#p-routing .open}
l0 only routes to a level and names the plan; l2-router surveys, sizes the change, then picks the adapter.

```flow
{
 "id": "routing",
 "caption": "Adapter choice moves from l0 into l2-router, after the survey, so it can size the change. Every adapter hands back to l0 to build and serve (unchanged). New: a visual route for one-off pages (D15–D17).",
 "views": {
  "before": "Today",
  "after": "Proposed"
 },
 "containers": [
  {
   "id": "l0",
   "label": "l0-plan-pilot",
   "kind": "service",
   "row": 0,
   "col": 0
  },
  {
   "id": "l2",
   "label": "l2-router",
   "kind": "service",
   "row": 0,
   "col": 1,
   "only": "after"
  }
 ],
 "nodes": [
  {
   "id": "req",
   "container": "l0",
   "shape": "start",
   "name": "Request",
   "sub": "plan, or a point a visual helps"
  },
  {
   "id": "vis",
   "container": "l0",
   "shape": "decision",
   "name": "Visual only?",
   "sub": "Claude judges (D17)",
   "only": "after"
  },
  {
   "id": "level",
   "container": "l0",
   "shape": "decision",
   "name": "Which level?"
  },
  {
   "id": "existing",
   "container": "l0",
   "shape": "stop",
   "name": "other levels",
   "sub": [
    "existing plan → comments.md",
    "plugin change → editing-rules.md"
   ]
  },
  {
   "id": "visual",
   "container": "l0",
   "shape": "stop",
   "name": "Visual page",
   "sub": [
    "session tmp dir, untabbed",
    "serve + copy URL (D16, D13)"
   ],
   "only": "after"
  },
  {
   "id": "name",
   "container": "l0",
   "shape": "action",
   "name": "Ask feature + plan name"
  },
  {
   "id": "kind",
   "container": "l0",
   "shape": "decision",
   "name": "Fix or new code?",
   "state": "removed",
   "only": "before"
  },
  {
   "id": "simple_b",
   "container": "l0",
   "shape": "stop",
   "name": "simple-code-change",
   "only": "before"
  },
  {
   "id": "large_b",
   "container": "l0",
   "shape": "stop",
   "name": "large-code-write",
   "only": "before"
  },
  {
   "id": "alone_b",
   "container": "l0",
   "shape": "stop",
   "name": "l2-router alone",
   "only": "before"
  },
  {
   "id": "survey",
   "container": "l2",
   "shape": "action",
   "name": "Survey code",
   "sub": "moved up: before routing",
   "state": "changed",
   "only": "after"
  },
  {
   "id": "code",
   "container": "l2",
   "shape": "decision",
   "name": "Code change?",
   "only": "after"
  },
  {
   "id": "alone",
   "container": "l2",
   "shape": "stop",
   "name": "router alone",
   "sub": "runbook, investigation",
   "only": "after"
  },
  {
   "id": "size",
   "container": "l2",
   "shape": "decision",
   "name": "≤30 lines, ≤3 files?",
   "only": "after"
  },
  {
   "id": "simple",
   "container": "l2",
   "shape": "stop",
   "name": "simple-code-change",
   "only": "after",
   "state": "changed",
   "sub": "now capped by size"
  },
  {
   "id": "agreed",
   "container": "l2",
   "shape": "decision",
   "name": "Details agreed?",
   "sub": "in this conversation",
   "only": "after"
  },
  {
   "id": "ask",
   "container": "l2",
   "shape": "decision",
   "name": "Interview or write?",
   "sub": "asks Ken",
   "only": "after"
  },
  {
   "id": "predet",
   "container": "l2",
   "shape": "stop",
   "name": "pre-determined-plan-write",
   "sub": "large-code-write renamed",
   "only": "after"
  },
  {
   "id": "unplanned",
   "container": "l2",
   "shape": "stop",
   "name": "unplanned-large-code-write",
   "sub": "flow 2",
   "only": "after"
  }
 ],
 "edges": [
  {
   "from": "req",
   "to": "level",
   "only": "before"
  },
  {
   "from": "req",
   "to": "vis",
   "only": "after"
  },
  {
   "from": "vis",
   "to": "level",
   "label": "no",
   "only": "after"
  },
  {
   "from": "vis",
   "to": "visual",
   "label": "yes",
   "only": "after"
  },
  {
   "from": "level",
   "to": "name",
   "label": "new plan"
  },
  {
   "from": "level",
   "to": "existing",
   "label": "not a new plan"
  },
  {
   "from": "name",
   "to": "kind",
   "only": "before"
  },
  {
   "from": "kind",
   "to": "large_b",
   "label": "new code",
   "only": "before"
  },
  {
   "from": "kind",
   "to": "simple_b",
   "label": "fix",
   "only": "before"
  },
  {
   "from": "kind",
   "to": "alone_b",
   "label": "other",
   "only": "before",
   "exit": "down"
  },
  {
   "from": "name",
   "to": "survey",
   "only": "after"
  },
  {
   "from": "survey",
   "to": "code",
   "only": "after"
  },
  {
   "from": "code",
   "to": "size",
   "label": "yes",
   "only": "after"
  },
  {
   "from": "code",
   "to": "alone",
   "label": "no",
   "only": "after"
  },
  {
   "from": "size",
   "to": "agreed",
   "label": "no",
   "only": "after"
  },
  {
   "from": "size",
   "to": "simple",
   "label": "yes",
   "only": "after"
  },
  {
   "from": "agreed",
   "to": "ask",
   "label": "yes",
   "only": "after"
  },
  {
   "from": "ask",
   "to": "unplanned",
   "label": "interview",
   "only": "after"
  },
  {
   "from": "ask",
   "to": "predet",
   "label": "write",
   "only": "after"
  },
  {
   "from": "agreed",
   "to": "unplanned",
   "label": "no",
   "only": "after"
  }
 ]
}
```

## Interview loop {#p-interview .open}
unplanned-large-code-write asks one question per turn on the page and wakes on the answer; it leaves for section writing only when Ken agrees decisions are done.

```flow
{
 "id": "interview",
 "caption": "unplanned-large-code-write: one question per turn, answered on the page, picked up by a watcher. Everything here is new.",
 "views": {
  "after": "Proposed"
 },
 "containers": [
  {
   "id": "cl",
   "label": "Claude session",
   "kind": "service",
   "row": 0,
   "col": 0,
   "state": "new"
  },
  {
   "id": "pg",
   "label": "Served page",
   "kind": "client",
   "row": 0,
   "col": 1,
   "state": "new"
  }
 ],
 "nodes": [
  {
   "id": "enter",
   "container": "cl",
   "shape": "start",
   "name": "unplanned loaded",
   "sub": "router survey done",
   "state": "new"
  },
  {
   "id": "ctx",
   "container": "cl",
   "shape": "action",
   "name": "Write handoff Context",
   "sub": "dirs + files from the survey",
   "state": "new"
  },
  {
   "id": "open",
   "container": "cl",
   "shape": "decision",
   "name": "Open points left?",
   "state": "new"
  },
  {
   "id": "qfold",
   "container": "cl",
   "shape": "action",
   "name": "Write qN fold",
   "sub": [
    "0..n context fences",
    "then the question fence"
   ],
   "state": "new"
  },
  {
   "id": "build",
   "container": "cl",
   "shape": "action",
   "name": "check + build",
   "state": "new"
  },
  {
   "id": "watch",
   "container": "cl",
   "shape": "call",
   "name": "Arm watcher",
   "sub": "qN.choice or cN.status",
   "state": "new"
  },
  {
   "id": "costs",
   "container": "cl",
   "shape": "decision",
   "name": "Explicit costs to weigh?",
   "sub": "once per question",
   "state": "new"
  },
  {
   "id": "chal",
   "container": "cl",
   "shape": "action",
   "name": "Add cN challenge",
   "sub": [
    "same fold; rebuild,",
    "re-arm on cN.status"
   ],
   "state": "new"
  },
  {
   "id": "decide",
   "container": "cl",
   "shape": "action",
   "name": "Heading → ## Dn decision",
   "sub": [
    "append handoff Context",
    "if it dug deeper; stage line"
   ],
   "state": "new"
  },
  {
   "id": "done",
   "container": "cl",
   "shape": "decision",
   "name": "Decisions done?",
   "sub": [
    "asks Ken; he can also",
    "end early at any point"
   ],
   "state": "new"
  },
  {
   "id": "write",
   "container": "cl",
   "shape": "stop",
   "outcome": "ok",
   "name": "Section writing",
   "sub": [
    "flow 3; leftovers →",
    "Open questions cards"
   ],
   "state": "new"
  },
  {
   "id": "ken",
   "container": "pg",
   "shape": "action",
   "name": "Ken answers",
   "sub": [
    "answer card or challenge reply",
    "(or \"next\" in chat)"
   ],
   "state": "new"
  },
  {
   "id": "state",
   "container": "pg",
   "shape": "store",
   "name": "serve.py",
   "sub": "plan.state.json",
   "state": "new"
  }
 ],
 "edges": [
  {
   "from": "enter",
   "to": "ctx"
  },
  {
   "from": "ctx",
   "to": "open"
  },
  {
   "from": "open",
   "to": "qfold",
   "label": "yes"
  },
  {
   "from": "qfold",
   "to": "build"
  },
  {
   "from": "build",
   "to": "watch"
  },
  {
   "from": "watch",
   "to": "ken"
  },
  {
   "from": "ken",
   "to": "state"
  },
  {
   "from": "state",
   "to": "costs",
   "label": "wake"
  },
  {
   "from": "costs",
   "to": "decide",
   "label": "no"
  },
  {
   "from": "costs",
   "to": "chal",
   "label": "yes"
  },
  {
   "from": "decide",
   "to": "open",
   "back": true
  },
  {
   "from": "open",
   "to": "done",
   "label": "no"
  },
  {
   "from": "done",
   "to": "write",
   "label": "yes"
  },
  {
   "from": "chal",
   "to": "ken"
  }
 ]
}
```

### qfold
A fold in `# Decisions`, `## qN <the question>`. Claude picks the context fences by what Ken needs to decide: none when the gist says it all; `before`/`after` and numbered steps when the choice touches few lines; a `flow` when it changes the path through the code; an `erd` for a table/column choice; `files` when where the code lives is the question. Prose stays to the gist.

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

### watch
A background Bash `until` loop (`run_in_background`, timeout up to 2 h; Monitor is for streams and caps at 30 min): no tokens while it waits, one wake-up turn when it fires. On timeout, "next" in chat picks up from the state file either way. Fires on `choice` only, so a note still being typed doesn't wake it early.

```pseudo-sh
until jq -e '.answers.q4.choice // empty' plan.state.json >/dev/null; do sleep 1; done
# a challenge waits on: .challenges.c4.status | IN("accepted","changed","rejected")
```

### costs
Only when the answer trades explicit costs against each other (a data migration vs a file of code). Generic "have you considered" pushback is not raised here; it waits for the later final-pass tab. A question is challenged at most once: after Ken replies, his choice stands.

### decide
Only the heading changes: `## q4 Where does the retry live?` → `## D4 Retry in the worker loop`. Fences and the answered card stay. When the question needed a deeper read, those files join the handoff Context; the stage line moves to `stage: decisions (q5)`.

## Section writing {#p-sections .open}
Both adapters write the plan one section per turn, flow first, and wait for "next" between sections; page comments are handled in one batch on "next".

```flow
{
  "id": "sections",
  "caption": "Today the whole plan.md is written in one go. Proposed: one section per turn, flow first, Ken reviews each before the next; the URL lands on the clipboard at the end.",
  "views": {"before": "Today", "after": "Proposed"},
  "containers": [
    {"id": "cl", "label": "Claude session", "kind": "service", "row": 0, "col": 0},
    {"id": "pg", "label": "Served page", "kind": "client", "row": 0, "col": 1, "only": "after"}
  ],
  "nodes": [
    {"id": "enter", "container": "cl", "shape": "start", "name": "Write phase", "sub": {"before": "adapter loaded", "after": "decisions done, or pre-determined loaded"}},
    {"id": "all", "container": "cl", "shape": "action", "name": "Write whole plan.md", "state": "removed", "only": "before"},
    {"id": "more", "container": "cl", "shape": "decision", "name": "Sections left?", "sub": "recipe order, flow first", "only": "after"},
    {"id": "write", "container": "cl", "shape": "action", "name": "Write one section", "sub": "stage line → next section", "only": "after"},
    {"id": "breaks", "container": "cl", "shape": "decision", "name": "Breaks a decision?", "only": "after"},
    {"id": "reopen", "container": "cl", "shape": "stop", "name": "Reopen as qN", "sub": "flow 2, then back here", "only": "after"},
    {"id": "build", "container": "cl", "shape": "action", "name": "check + build"},
    {"id": "batch", "container": "cl", "shape": "action", "name": "Handle open comments", "sub": "one batch: edit, reply in state", "only": "after"},
    {"id": "copy", "container": "cl", "shape": "action", "name": "pbcopy page URL", "sub": "D13", "only": "after"},
    {"id": "done", "container": "cl", "shape": "stop", "outcome": "ok", "name": "Plan done", "sub": {"before": "URL + path in chat", "after": "URL on clipboard; not approval to build"}},

    {"id": "read", "container": "pg", "shape": "action", "name": "Ken reads, comments", "sub": "no watcher", "only": "after"},
    {"id": "next", "container": "pg", "shape": "action", "name": "\"next\" in chat", "only": "after"}
  ],
  "edges": [
    {"from": "enter", "to": "all", "only": "before"},
    {"from": "all", "to": "build", "only": "before"},
    {"from": "build", "to": "done", "only": "before"},

    {"from": "enter", "to": "more", "only": "after"},
    {"from": "more", "to": "write", "label": "yes", "only": "after"},
    {"from": "write", "to": "breaks", "only": "after"},
    {"from": "breaks", "to": "build", "label": "no", "only": "after"},
    {"from": "breaks", "to": "reopen", "label": "yes", "only": "after"},
    {"from": "build", "to": "read", "only": "after"},
    {"from": "read", "to": "next", "only": "after"},
    {"from": "next", "to": "batch", "only": "after"},
    {"from": "batch", "to": "more", "back": true, "only": "after"},
    {"from": "more", "to": "copy", "label": "no", "only": "after", "exit": "down"},
    {"from": "copy", "to": "done", "only": "after"}
  ]
}

```

### more
Order is the adapter's recipe: the flow (with its node notes), then Schema when tables change, the work folds, Files, Verify, then any opt-in tab Ken asked for. pre-determined enters here directly, with no Decisions tab. Context is not its own turn: the flow's gist and node notes carry it.

### breaks
Checked while writing, not after: when the section can't be drawn without contradicting a `Dn` (an extra call D3 didn't account for), stop, add `qN` to `# Decisions` with the conflict as its context, and run it through the interview loop. The section is written after the answer.

### batch
On "next": read every `status: open` comment in the state file, edit `plan.md` or not, reply on each (`comments.md`), rebuild once. A comment that needs Ken's call is answered in chat and the loop waits; otherwise straight on to the next section.

## Handoff and resume {#p-resume .open}
The handoff file holds what plan.md can't: the files to read, the stage, and a brief only when Ken asks; a lost session resumes from the stage line and the state file.

```flow
{
 "id": "resume",
 "caption": "The handoff file carries only what plan.md can't: what to read, the stage, and (on request) a short brief. A lost session resumes from the stage line and the state file.",
 "views": {
  "before": "Today",
  "after": "Proposed"
 },
 "containers": [
  {
   "id": "old",
   "label": "Old session",
   "kind": "service",
   "row": 0,
   "col": 0,
   "only": "after"
  },
  {
   "id": "new",
   "label": "New session (l0)",
   "kind": "service",
   "row": 0,
   "col": 1
  }
 ],
 "nodes": [
  {
   "id": "ask",
   "container": "old",
   "shape": "start",
   "name": "Ken: \"handoff\"",
   "only": "after"
  },
  {
   "id": "brief",
   "container": "old",
   "shape": "action",
   "name": "Write handoff prompt",
   "sub": [
    "a few lines: where we are,",
    "what's next; never plan content"
   ],
   "only": "after"
  },
  {
   "id": "lost",
   "container": "old",
   "shape": "start",
   "name": "Session lost",
   "sub": "closed, crashed, compacted",
   "only": "after"
  },
  {
   "id": "start_b",
   "container": "new",
   "shape": "start",
   "name": "New session",
   "only": "before"
  },
  {
   "id": "start",
   "container": "new",
   "shape": "start",
   "name": "\"resume plan X\"",
   "only": "after"
  },
  {
   "id": "cold",
   "container": "new",
   "shape": "stop",
   "name": "Starts cold",
   "sub": "Ken re-explains; Claude re-surveys",
   "state": "warn",
   "only": "before"
  },
  {
   "id": "find",
   "container": "new",
   "shape": "action",
   "name": "Find plan folder",
   "sub": "plans_root or docs/levels",
   "only": "after"
  },
  {
   "id": "read",
   "container": "new",
   "shape": "action",
   "name": "Read Context files",
   "sub": "only what the handoff lists",
   "only": "after"
  },
  {
   "id": "has",
   "container": "new",
   "shape": "decision",
   "name": "Handoff prompt?",
   "only": "after"
  },
  {
   "id": "use",
   "container": "new",
   "shape": "action",
   "name": "Take the brief",
   "only": "after"
  },
  {
   "id": "infer",
   "container": "new",
   "shape": "action",
   "name": "Infer from stage line",
   "sub": "+ plan.state.json answers, comments",
   "only": "after"
  },
  {
   "id": "serve",
   "container": "new",
   "shape": "action",
   "name": "serve.py start",
   "sub": "no-op if still running",
   "only": "after"
  },
  {
   "id": "stage",
   "container": "new",
   "shape": "decision",
   "name": "Stage?",
   "only": "after"
  },
  {
   "id": "q",
   "container": "new",
   "shape": "stop",
   "outcome": "ok",
   "name": "Re-arm watcher",
   "sub": "on the open qN; flow 2",
   "only": "after"
  },
  {
   "id": "s",
   "container": "new",
   "shape": "stop",
   "outcome": "ok",
   "name": "Wait for \"next\"",
   "sub": "flow 3",
   "only": "after"
  }
 ],
 "edges": [
  {
   "from": "start_b",
   "to": "cold",
   "only": "before"
  },
  {
   "from": "ask",
   "to": "brief",
   "only": "after"
  },
  {
   "from": "brief",
   "to": "start",
   "label": "new session",
   "only": "after"
  },
  {
   "from": "lost",
   "to": "start",
   "only": "after"
  },
  {
   "from": "start",
   "to": "find",
   "only": "after"
  },
  {
   "from": "find",
   "to": "read",
   "only": "after"
  },
  {
   "from": "read",
   "to": "has",
   "only": "after"
  },
  {
   "from": "has",
   "to": "use",
   "label": "yes",
   "only": "after"
  },
  {
   "from": "has",
   "to": "infer",
   "label": "no",
   "only": "after"
  },
  {
   "from": "use",
   "to": "serve",
   "only": "after"
  },
  {
   "from": "infer",
   "to": "serve",
   "only": "after"
  },
  {
   "from": "serve",
   "to": "stage",
   "only": "after"
  },
  {
   "from": "stage",
   "to": "q",
   "label": "decisions",
   "only": "after"
  },
  {
   "from": "stage",
   "to": "s",
   "label": "writing",
   "only": "after"
  }
 ]
}
```

### start
A new l0 route beside "existing plan": "resume plan X" (or "resume" with one plan in progress). l0 owns it because it's a level-routing call; l2-router's handoff rules say what the file holds.

### read
The handoff file, `<plan>.handoff.md` beside `plan.md` (`HANDOFF.md` inside a plan folder). Under `docs/` it needs minimal front matter, since every doc there must pass `render.py check`.

```markdown
## Context
- `services/shop/cart/` (dir)
- `services/shop/cart/saved.go`, `pricing/quote.go`

stage: decisions (q5)
```

### infer
No brief: the stage line names the phase; `plan.state.json` says which `qN` has a `choice` and which comments are open. Answered questions whose heading isn't yet `Dn` are finished first.

## Files {#p-files}
Every path the change touches; history docs (`*-init.md`, `*-update-*.md`) and the L3 test fixture keep the old name.

```files
l0/l0-plan-pilot/SKILL.md
- New plan: name → `serve.py start` → hand to l2-router (no adapter pick); serving moves up so question 1 has a page.
- New "Resume plan" section (flow 4).
- Plan done: `pbcopy` the URL (D13), skipped without `pbcopy`.
l0/l0-plan-pilot/references/editing-rules.md
- L2 adapter row: the three new names.
l2/l2-router/SKILL.md
- Workflow: survey → size and route (flow 1, D2) → adapter; one-line route message.
- Section writing loop (flow 3) and handoff rules (D11), shared by both adapters.
l2/l2-router/references/handoff.md
- New: file name, Context / stage line / brief, when each is written, resume inference.
l2/l2-router/references/sections.md
- New `# Decisions` tab: `qN` fold (0..n context fences, then `question`), `Dn` heading rewrite.
l2/l2-adapter-unplanned-large-code-write/SKILL.md
- New: interview loop (flow 2): fence choice by size, watcher command, costs rule, done check; then flow 3 with pre-determined's recipe.
l2/l2-adapter-unplanned-large-code-write/template.md
- New: front matter `tabs: decisions, plan`, one `qN` fold skeleton.
l2/l2-adapter-large-code-write/ → l2/l2-adapter-pre-determined-plan-write/
- `git mv`; name, description, `type`; `tabs: plan` (D12); Testing section opt-in.
l2/l2-adapter-simple-code-change/SKILL.md
- Pick it for: ≤ ~30 changed lines, ≤ 3 files; picked by l2-router.
l2/l2-router/references/examples/flow-node-notes/{before,after}.md
- `type:` → pre-determined.
docs/levels/l2/l2-adapter-pre-determined-plan-write/
- `git mv` of the large-code-write docs; skill doc rewritten.
docs/levels/l2/l2-adapter-unplanned-large-code-write/
- New skill doc + `-init.md` (test_every_skill_has_docs).
docs/levels/l0/l0-plan-pilot/l0-plan-pilot.md, docs/levels/l2/l2-router/l2-router.md, docs/levels/l2/l2-adapter-simple-code-change/l2-adapter-simple-code-change.md
- Match the skill changes.
docs/OVERVIEW.md, README.md
- Adapter list and routing.
.claude-plugin/plugin.json
- 0.4.0 → 0.5.0.
l0/l0-plan-pilot/SKILL.md (D15–D17)
- `description`: the proposed text in the Triggering flow's `helps` note.
- New "Visual" section: "Visual only?" check first (D17 line), untabbed page in `$CLAUDE_JOB_DIR/tmp/visuals/<slug>/` else `mktemp -d`, serve, `pbcopy` URL.
~/Library/CloudStorage/GoogleDrive-kfoss@dwventures.com/My Drive/claude-skills/html-plan/SKILL.md
- `description`: "Use only when the user names html-plan." (outside this repo)
~/.claude/skills/flow-svg/SKILL.md, ~/Library/CloudStorage/GoogleDrive-kfoss@dwventures.com/My Drive/claude-skills/erd-svg/SKILL.md
- `description`: "Use only when the user names flow-svg / erd-svg." (outside this repo)
~/.claude/projects/-Users-kenfoss-github-dailywire-ai-config/memory/feedback-planning-workflow.md
- After it lands: planning uses plan-pilot; html-plan by name only.
```

## Verify {#p-verify}
Tests pass, then one real run per route.

- [ ] `python3 -m unittest discover -s l3/l3-plan-render/tests -t l3/l3-plan-render/tests` and `python3 -m unittest discover -s tests`
- [ ] `grep -rn large-code-write` finds only history docs and the L3 fixture
- [ ] A ≤30-line fix routes to simple-code-change with no question asked
- [ ] Greenfield with no prior chat: unplanned, page served before q1, watcher wakes on a page answer within a few seconds
- [ ] Greenfield discussed in chat: "interview or write?" asked; "write" → pre-determined, section by section, no Decisions tab
- [ ] A cost-trade answer gets one `cN`; a plain answer gets none
- [ ] Kill the session mid-interview; "resume plan X" re-arms the watcher on the open `qN` without a brief
- [ ] Plan done puts the page URL on the clipboard
- [ ] "draw this endpoint's flow" (no skill named) loads l0 and serves a visual page from the tmp dir
- [ ] A 3-line one-file fix explained in chat stays a code block
- [ ] html-plan / flow-svg / erd-svg load only when named
