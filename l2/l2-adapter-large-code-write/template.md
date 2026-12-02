---
title: TODO(plan) 2-4 words
contract: 1
type: l2-adapter-large-code-write
eyebrow: TODO(plan) repo · TICKET · yyyy-mm-dd
h1: TODO(plan) the goal as one sentence
summary: TODO(plan) what gets built, where, and the one decision.
chips: TODO(plan) service | new endpoint | tables?
tabs: plan, questions, testing
---
# Plan

## Context {#p-context}
TODO(plan) what exists today and why it isn't enough.

## Flow {#p-flow .open}
TODO(plan) one paragraph that reads the chart.

```flow
{
  "id": "TODO-plan-flow",
  "caption": "TODO(plan) what changed and why it matters",
  "nodes": [ { "id": "entry", "shape": "start", "name": "TODO(plan)", "state": "new" } ],
  "edges": []
}
```

## Files {#p-files}
TODO(plan) one line: every path the work touches.

```files
path/to/new_file
- TODO(plan) one line per change
```

## 01 TODO(plan) first piece the flow can't hold {#p-01}
TODO(plan) one or two lines.

```pseudo-lang path/to/new_file
TODO(plan) the lines that carry the decision
```

## Verify {#p-verify}
TODO(plan) what proves it, in one line.

- [ ] TODO(plan) check

# Open questions

```question q1
title: TODO(plan) the question
context: TODO(plan) why it matters, what each option costs
- a* TODO(plan) Option — consequence
- b TODO(plan) Option — consequence
```

# Testing

## Tests {#t-cases}
TODO(plan) one line naming the cases.

| Test | Covers | Call | Expect |
|---|---|---|---|
| T1 | TODO(plan) | `TODO(plan)` | TODO(plan) |

Not covered: TODO(plan) and what watches it instead.

## Flow coverage {#t-flow}
TODO(plan) one line: the tests laid on the Plan tab's flow.

```testflow TODO-plan-flow
T1 entry
```
