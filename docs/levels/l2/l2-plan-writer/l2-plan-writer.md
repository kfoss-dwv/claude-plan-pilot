---
title: l2-plan-writer
contract: 1
doc: skill
skill: l2/l2-plan-writer
status: landed
summary: The L2 router: shared writing rules, render-contract pin, and how to answer questions, challenges and comments.
---
## Contract pin {#pin .open}
`render-contract: 1` in SKILL.md must equal `contract:` in CONTRACT.md; the render lock checks the staged pair.

## Workflow {#workflow}
Survey → write plan.md → `render.py check` → build → hand back to L0 to serve.

## References {#refs}
- `references/sections.md`: what goes in each tab (ported from html-plan, HTML snippets dropped), flow node notes (`### <node id>` after a flow fence, opened from the Enlarge viewer), plus related table rows (`#` / `>` headers) on any tab.
- `references/examples/flow-node-notes/`: a before/after pair for flow node notes (one box split into its real calls, each confusing node given a stand-alone note).
- `references/comments.md`: the `plan.state.json` rows and how to answer them.
