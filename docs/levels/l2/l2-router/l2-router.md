---
title: l2-router
contract: 1
doc: skill
skill: l2/l2-router
status: landed
summary: The L2 router: surveys, sizes the change and picks the adapter; shared writing rules, section-by-section writing, the handoff file, render-contract pin, and how to answer questions, challenges and comments.
---
## Contract pin {#pin .open}
`render-contract: 1` in SKILL.md must equal `contract:` in CONTRACT.md; the render lock checks the staged pair.

## Workflow {#workflow}
Survey → size and route (one-line route message) → adapter writes plan.md → `render.py check` → build → hand back to L0.

| change | adapter |
|---|---|
| not code (runbook, investigation) | `l2-router` alone |
| ≤ ~30 lines, ≤ 3 files | `l2-adapter-simple-code-change` |
| larger, details not agreed | `l2-adapter-unplanned-large-code-write` |
| larger, details agreed in chat | asks "interview or write?": unplanned or `l2-adapter-pre-determined-plan-write` |

## Section writing {#sections}
The large adapters write one section per turn, flow first, and wait for "next"; open page comments are handled in one batch on "next". A section that breaks a decision reopens it as a `qN`.

## References {#refs}
- `references/sections.md`: what goes in each tab (ported from html-plan, HTML snippets dropped), the Decisions tab (`qN` folds, `Dn` rewrite), flow node notes (`### <node id>` after a flow fence, opened from the Enlarge viewer), plus related table rows (`#` / `>` headers) on any tab.
- `references/examples/flow-node-notes/`: a before/after pair for flow node notes (one box split into its real calls, each confusing node given a stand-alone note).
- `references/comments.md`: the `plan.state.json` rows and how to answer them.
- `references/handoff.md`: the handoff file (Context, stage line, brief on request) and how l0 resumes from it.
