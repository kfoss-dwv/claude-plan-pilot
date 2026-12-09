---
title: l2-adapter-simple-code-change
contract: 2
doc: skill
skill: l2/l2-adapter-simple-code-change
status: landed
summary: Adapter for a fix or change to existing code: today's code first, then red/green before/after pairs.
---
## Recipe {#recipe .open}
Context with a `before` fence → optional small flow → optional schema change → one fold per change with its before/after pair → Files.

Tabs `plan, questions`; testing off by default; gists of two lines or less.

## Picked by {#picked}
l2-router after its survey, when the change is ≤ ~30 lines and ≤ 3 files. No question asked.
