---
title: l1-erd-svg
contract: 2
doc: skill
skill: l1/erd/draw
status: landed
summary: ERD table cards with crow's-foot cardinality from a JSON spec. In a plan, an erd fence is the embed.
---
## Spec {#spec .open}
Tables on a column grid, relations with `card` ends, new/changed/legacy variants. Full reference in `l1/erd/draw/SKILL.md` (was `l1/l1-erd-svg/`; `name: l1-erd-svg` is unchanged). The `erd` component (l1-components.md) wraps it.

## Tags {#tags}
Table groups carry `data-node="<table id>"`, column rows `data-node="<table>.<col>"`.
