---
title: feature folders update
contract: 1
doc: update
skill: l0/l0-plan-pilot
status: landed
summary: Plans go to <plans_root>/<feature>/<plan>/ with the feature and plan name asked from the user before any folder is made. path_template and the plan-pilot/ subfolder are gone.
chips: L0 · destination | contract stays 1
---
# Plan

## Destination {#p-dest .open}
- New step 1: ask the user for the feature and the plan name in one question, offering the existing folders under `plans_root` plus suggested new names. Skips whichever one the request already names.
- Path is `<plans_root>/<feature>/<plan>/plan.md`; no `plan-pilot/` level. One folder per plan, because `index.html` and `plan.state.json` sit beside `plan.md`.

## Plumbing {#p-plumbing}
- `plugin.json`: `path_template` removed, `plans_root` description says the layout; version 0.3.0 → 0.4.0.
- README and `OVERVIEW.md` show the new layout. Existing plans under `<project>/plan-pilot/<slug>/` are not moved.
