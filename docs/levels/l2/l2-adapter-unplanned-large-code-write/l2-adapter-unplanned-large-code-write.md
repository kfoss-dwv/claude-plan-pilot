---
title: l2-adapter-unplanned-large-code-write
contract: 2
doc: skill
skill: l2/l2-adapter-unplanned-large-code-write
status: landed
summary: Adapter for large work whose design is still open: an interview on the served page, one question per turn, recorded in a Decisions tab; then the pre-determined recipe section by section.
---
## Interview loop {#interview .open}
Handoff Context → `qN` fold (0..n context fences, then `question`) → check + build → background watcher on `answers.qN.choice` → optional `cN` challenge when the answer trades explicit costs → heading becomes `## Dn` → next open point.

Claude decides how many questions and calls the interview done ("decisions done, ready to write?"); the user can end early and leftovers become Open questions cards.

## Then {#then}
The plan tab, written with pre-determined's recipe, one section per turn. A section that breaks a `Dn` reopens it as a new `qN`.

Tabs `decisions, plan`; others only on request.
