---
title: l2-adapter-unplanned-large-code-write init
contract: 1
doc: init
skill: l2/l2-adapter-unplanned-large-code-write
status: landed
summary: How l2-adapter-unplanned-large-code-write was first built, from l2-router-update-interview-flow.md (2026-12-04). A record: never edited after landing.
---
## Origin {#origin .open}
Split out of large-code-write (D1): large work with open design gets an interview before the plan.

- One question per turn on the served page; a background watcher wakes Claude on the answer (D5).
- Answered question → heading rewrite to `Dn` only (D6); one challenge only on weighed costs (D7).
- Claude calls the interview done (D8); decisions first, then sections (D9).
