---
title: rename update
contract: 2
doc: update
skill: l2/l2-router
status: landed
summary: l2-plan-writer is renamed l2-router; the adapters become l2-adapter-simple-code-change and l2-adapter-large-code-write. Contents unchanged; every reference, the render lock's router path and the docs folders follow the new names.
chips: L2 · rename | contract stays 1
---
# Plan

## Rename {#p-rename .open}
- `l2/l2-plan-writer/` → `l2/l2-router/`
- `l2/l2-simple-code-change/` → `l2/l2-adapter-simple-code-change/`
- `l2/l2-large-code-write/` → `l2/l2-adapter-large-code-write/`

SKILL.md `name:`, headings and template `type:` follow. No rule changes.

## Plumbing {#p-plumbing}
- `scripts/render_lock.py` `ROUTER` points at the new SKILL.md (else every L3 commit reads `render-contract None` and is blocked); `tests/test_render_lock.py` follows.
- l0 routing, editing rules, README and `OVERVIEW.md` name the new skills.
- l3 `SKILL.md`, `CONTRACT.md` and the render fixtures follow the new names (wording only; contract stays 1).
- Docs folders renamed; the `*-init.md` docs keep their old text (a record).
- `plugin.json` version 0.2.0 → 0.3.0: skill names changed.
