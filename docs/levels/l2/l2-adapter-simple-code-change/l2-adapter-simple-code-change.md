---
title: l2-adapter-simple-code-change
contract: 1
doc: skill
skill: l2/l2-adapter-simple-code-change
status: landed
summary: Adapter for a fix or change to existing code: today's code first, then red/green before/after pairs.
---
## Recipe {#recipe .open}
Context with a `before` fence → optional before/after flow → one fold per change with a pair → Verify.

Tabs `plan, questions`; testing off by default; gists of two lines or less.

## Picked by {#picked}
l2-router after its survey, when the change is ≤ ~30 lines and ≤ 3 files. No question asked.
