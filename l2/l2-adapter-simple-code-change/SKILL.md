---
name: l2-adapter-simple-code-change
description: claude-plan-pilot L2 adapter for a fix or logic change to existing code (one endpoint, handler or function, usually one service). Code-first plan.md with today's code and red/green before/after pairs. Picked by l2-router (≤ ~30 changed lines, ≤ 3 files); loads l2-router first.
---

# l2-adapter-simple-code-change

Load **l2-router** first (workflow, rules, CONTRACT.md). This adapter only sets the
section recipe. Start from `template.md` beside this file; front matter `type: l2-adapter-simple-code-change`.

**Picked for:** a bug fix or behaviour change in code that exists, ≤ ~30 changed lines and
≤ 3 files; l2-router sizes it after the survey and asks nothing. Anything larger goes to
l2-adapter-unplanned-large-code-write or l2-adapter-pre-determined-plan-write.

## Section recipe (Plan tab)

1. `## Context {#p-context}`: gist = the problem in one line. Then the real code as a lone
   `before` fence (`bug` when something is wrong; without `bug` it marks the area of change),
   plus `> [!bug]` for a prod error.
2. Optional flow: when a small chart makes the change clearer. One spec with the change
   marked by state (`new`, `changed`, `removed`); one figure, kept small.
3. Optional schema change: an `erd` fence when the change adds or alters tables, columns or
   joins, marked by state (`new`, `changed`, `legacy`).
4. `## 01 …` one fold per change, in landing order: gist (≤ 2 lines). Every code change
   shows its `before` / `after` pair for the same lines (identical context lines, so only
   the change is marked), even when a flow is present. A ledger when numbers move.
5. `## Files {#p-files}`: one `filetree` fence, a line per file (`A|M|D path — reason`).

Tabs: `plan, questions`. Testing is off unless the user asks or the change spans services.
Keep it short: 2–4 work folds, 1–4 questions.

## Worked example

````markdown
## 01 Pass the full promo credit {#p-01}
Skip `prorate` for promo plans so the vendor sees the whole credit.
```go services/billing/upgrade.go:212 before bug
	credit := prorate(sub.Plan.Price, sub.DaysLeft(), sub.Plan.TermDays)
```
```go services/billing/upgrade.go:212 after
	credit := sub.Plan.Price
	if !sub.Plan.Promo {
		credit = prorate(sub.Plan.Price, sub.DaysLeft(), sub.Plan.TermDays)
	}
```
````
