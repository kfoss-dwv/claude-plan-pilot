---
title: table relations update
contract: 1
doc: update
skill: l3/l3-plan-render
status: in-progress
summary: GFM tables can relate rows: a `#` header marks a row's key, a `>` header marks the keys it links to. Clicking a row lights the rows it links to and the rows that link to it. Generic; the renderer knows nothing about what the keys mean. Major render change; contract stays 1.
chips: L3 · major render change | contract stays 1 | first user: post-endpoints Metrics tab
---
# Plan

## Writer syntax {#p-syntax .open}
Two header suffixes, stripped when rendered. Ids are code spans, so prose in the same cell is fine.

```text
| Metric | Trigger | Alarm # | Threshold |                         ← "#": the cell's first code span is the row's key
| `NotifyFailed` | publish not 200 | `notify-failed-alarm` | > 1 · 1m |

| Composite | Alarms > | Action |                                  ← ">": every code span in the cell is a link to a key
| `api-composite-alarm` | `api-5xx-alarm`, `notify-failed-alarm` | Bake; prod SNS |
```

- A row may have both a key and links; a table may have at most one `#` column, any number of `>` columns.
- A `#` cell with no code span (e.g. `—`) leaves the row unkeyed.
- Plain tables (no `#`/`>` header) render exactly as today. No existing plan has a header ending ` #` or ` >`, so no old `.md` renders differently and the contract stays 1 (a bump would fail check on every `contract: 1` page).

## Behaviour {#p-behaviour .open}
Selection only, scoped to the row's tab panel (`.panel`).

- Click a row with links: it gets `rel-sel`; rows whose key it links to get `rel-lit`.
- Click a keyed row: rows whose links include its key also get `rel-lit` (reverse).
- A row with both does both. Every other related row in the panel gets `rel-dim`.
- Clicking the selected row again, or Esc, clears. Related rows get a pointer cursor.

## Lint (render.py check) {#p-lint}
- A link to a key no row on the page declares: error, on the linking row's line.
- Two rows declaring the same key: error.
- Two `#` columns in one table: error.

## Files {#p-files}
```files
l3/l3-plan-render/scripts/render.py
- `table_relations(page)`, one pass over the tokens in build() before anything renders: strip a trailing ` #` / ` >` from header cells, set `data-key` / `data-links` (JSON) on body `tr_open` tokens, lint. Tables registry row notes.
l3/l3-plan-render/assets/plan.js
- One delegated click handler on `tr[data-key], tr[data-links]`; Esc clears.
l3/l3-plan-render/assets/plan.css
- `rel-sel`, `rel-lit`, `rel-dim`, pointer cursor; light and dark.
l3/l3-plan-render/CONTRACT.md
- The two suffixes in the markdown rules.
l2/l2-plan-writer/references/sections.md
- "Related table rows": when to relate tables; the syntax rule stays in CONTRACT.md.
scripts/render_lock.py · tests/test_render_lock.py · README · OVERVIEW · BUGBOT · l0 editing-rules
- The lock no longer requires an l2-plan-writer change; it still blocks contract drift and asks for a reason.
l3/l3-plan-render/tests/
- test_render: attributes, stripped headers, the three lint errors, plain tables unchanged; goldens regenerated.
docs/levels/l3/l3-plan-render/l3-plan-render.md · docs/levels/l0/l0-plan-pilot/l0-plan-pilot.md · docs/levels/l2/l2-plan-writer/l2-plan-writer.md · docs/COMPONENTS_AVAILABLE.md
- Same PR (Bugbot); `render.py components --write`.
```

## Sequencing {#p-sequencing}
- Build this on top of the current edits. This will be part of the same PR.
- The commit is Ken's (husky asks for a reason on `l3/`).
- Then the post-endpoints Metrics tab: `Alarm #` on the three metric tables, `Alarms >` on the composite table.
