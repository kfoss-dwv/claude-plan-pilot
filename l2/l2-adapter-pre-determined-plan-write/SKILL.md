---
name: l2-adapter-pre-determined-plan-write
description: claude-plan-pilot L2 adapter for greenfield work whose details are already agreed in the conversation (a new endpoint, service, job, pipeline or table). Flow-first plan.md with the chart at the centre, pseudo-code for logic that doesn't fit a box, an ERD when tables are added. Written section by section, no interview. Picked by l2-router; loads l2-router first.
---

# l2-adapter-pre-determined-plan-write

Load **l2-router** first (workflow, rules, CONTRACT.md, section writing, handoff). This
adapter only sets the section recipe. Start from `template.md` beside this file; front matter
`type: l2-adapter-pre-determined-plan-write`.

**Picked for:** new code or a new system over the size threshold whose details the user and
Claude already settled in chat, when the user answers "write" to "interview or write?". Not
for a fix to existing code (l2-adapter-simple-code-change) or open design
(l2-adapter-unplanned-large-code-write).

## Section recipe (Plan tab)

Written one section per turn, in this order (l2-router, Section writing).

1. `## Context {#p-context}`: what exists today and why it isn't enough; the real code the
   new work plugs into, with its locator.
2. `## Flow {#p-flow .open}`: the centre of the tab. One paragraph that reads the chart,
   then a `flow` spec (containers for services / vendors / clients; new parts `"state": "new"`;
   load **l1-flow-svg** for the spec format). Text elsewhere only covers what didn't fit in
   the boxes. A box that hides how it works gets a `### <node id>` note after the fence:
   English, then the node's code, readable on its own (l2-router `references/sections.md`,
   Flow node notes).
3. `## Schema {#p-schema}` with an `erd` spec when the work adds or changes a table
   (load **l1-erd-svg**).
4. `## 01 …` work folds in landing order: gist, `files`, then `pseudo-<lang>` fences: the
   real language cut down to the lines that carry the decision (no imports, logging or
   error plumbing unless that is the point). Real code only where it already exists.
   Logic and responses the flow and its node notes hold are not repeated. Files go in one
   `## Files {#p-files}` fold after the flows; a fold left with nothing else is dropped and
   the rest renumbered (`references/sections.md`, Say it once).
5. `## Verify {#p-verify}`: `- [ ]` checks.

Tabs: `plan`. Every other tab is opt-in, added only when the user asks: `questions`,
`testing` (a `## Tests` fold with the T1… table, then a `testflow` coverage fold on the Plan
tab's flow; l2-router `references/sections.md`), `challenges`.

## Worked example

````markdown
## 02 Restore handler {#p-02}
Re-price every line before it becomes the live cart.
```files
services/shop/cart/saved.go
- `Restore(ctx, savedID)`: re-price, drop missing SKUs, write the live cart.
```
```pseudo-go services/shop/cart/saved.go
func Restore(ctx, savedID) (Cart, error) {
	saved := db.Get(savedID)            // 404 when missing or expired
	quotes := pricing.Quote(saved.Lines)
	return store.Put(Cart{Lines: keep(saved.Lines, quotes)})
}
```
````
