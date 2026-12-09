---
title: plan-render contract
contract: 2
doc: skill
skill: l3/l3-plan-render
summary: The markdown syntax l3-plan-render turns into HTML, 1:1. Writers (l2) only ever produce this.
chips: contract 2 | l3 | locked
---
# Contract

## Rules {#rules .open}
One `.md` file in, one self-contained `.html` out (`plan.md` → `index.html`, `X.md` → `X.html`). Every block maps to one HTML block tagged with its source lines.

- No raw HTML outside an `html-block` fence (markdown-it runs with HTML off, so it would show as text).
- Write each thing once. The page is generated; never edit the `.html`.
- `TODO(plan)` anywhere fails `render.py check`.
- Bump `contract:` here (and `render-contract:` in l2-router) for any change that makes an old `.md` render differently.

## Front matter {#front-matter}
Plain `key: value` lines between `---` lines. A trailing ` # comment` is dropped.

| key | required | meaning |
|---|---|---|
| `title` | yes | 2–4 word name: browser tab and gallery |
| `contract` | yes | this file's version, `2` |
| `type` | no | adapter that wrote it, e.g. `l2-adapter-simple-code-change` |
| `eyebrow` | no | `repo · ticket · yyyy-mm-dd` |
| `h1` | no | the one-sentence problem; defaults to `title` |
| `summary` | no | 2–3 sentences, inline markdown OK |
| `chips` | no | `a \| b \| c`, the first one highlighted |
| `tabs` | no | panel order by id: `plan, questions, testing` |
| `doc` `skill` `status` | no | docs only: `overview \| components \| skill \| init \| update`, `l3/l3-plan-render`, `planned \| in-progress \| landed` |

## Structure {#structure}
H1 = tab, H2 = fold. Everything else is a block inside a fold, or the tab's intro when it sits above the first H2.

```text
# Plan                      tab id plan        (also: # Open questions -> questions, # Testing -> testing,
# Open questions            tab id questions    # Challenging the design -> challenges; anything else -> slug)
## Context {#p-context}     fold; id optional (default p-<slug>, or p-03 for "## 03 Title")
First paragraph = the gist shown while the fold is closed (one or two lines).
## 03 Title {.open}         a leading 2-digit number becomes the fold number; .open starts expanded
```

No H1 at all = one untabbed page (docs). With H1s, nothing may sit above the first one.

## Fences {#fences}
The fence's first info word picks the component: an L1 component when `l1/route.py` routes the word, else an engine fence.

A word routed in `l1/route.py` goes to that L1 component (`flow`, `erd`, `testflow`, `filetree`, `files`, `question`, `challenge`, `ledger`, `html-block`): its syntax is in `docs/COMPONENTS_AVAILABLE.md`, generated from each component's `COMPONENT` row, with its `VERSION`. Every other fence is an engine fence:

| info string | body |
|---|---|
| `go path/x.go:212` | real code; the path:line renders as a locator. The language word colours it (go, ts/js, py, json, sql, sh, yaml; `pseudo-<lang>` too); anything else stays plain |
| `go path/x.go:212 before [bug]` then `go path/x.go:212 after` | adjacent pair; changed lines auto-marked (after green; before red with `bug`, else violet). Lone `before` = today's code, unmarked |
| `pseudo-go [path]` | pseudo-code in that language, tagged pseudo |
| anything else | plain code block (`html`, `json`, `text` …) |

Two route flags are handled here, for any component that sets them: `notes` (every `###` section after the fence, to the end of the fold, is handed to the component: a flow's node notes, a test flow's step notes) and `group` (a run of fences with the same word is wrapped in one `<div class="cards">` or `ledgers`).

## Engine API {#engine-api}
All a component's `check(page, tok, args)` and `render(page, tok, parsed, cells=())` may call. Locked with the engine: changing it is an L3 change.

| engine API | for |
|---|---|
| `page.err(line, msg)` / `page.warn(line, msg)` | check output |
| `page.json(tok)` / `page.bad(tok, title, msg)` | parse a JSON spec (None after an error) / the red callout |
| `page.figure(kind, tok, figs, caption, dotted=False)` / `page.tag_figure(tok, figs)` | `.fig` wrapper + node and edge `data-md` (`dotted`: `table.col` ids) |
| `page.side_notes(where, fid, nodes, cells, hint)` / `page.node_data(nodes)` | `### <node id>` notes for the viewer's side panel |
| `page.keyed(tok)` | `key: value`, `- option`, free-text lines |
| `page.blocks(blocks)` / `page.table_rows()` / `page.component(word)` | render nested markdown / every table row by first cell / another component's module |
| `page.spec_ids`, `page.qids`, `page.cids`, `page.ids`, `page.test_ids`, `page.deps`, `page.path`, `page.tokens` | unique ids, files read (serve rebuilds when one is saved), the source |
| `esc`, `inline`, `markdown`, `rng`, `fence_lines` from `plan_engine` | escaping, inline / block markdown, `data-md` ranges, the fence body |

A component's `ASSETS` (css, js) and its draw script's css are inlined once per page that uses the fence.

## Inline blocks {#inline}
- `> [!bug] Title` (also `[!ok]`, `[!note]`, `[!warn]`): callout; the rest of the quote is its body.
- `- [ ] item` lists: check list.
- GFM tables, lists, `code`, **bold**, links: as markdown.
- Table diff cells: a body cell starting `+ ` (new, blue), `~ ` (changed, dashed blue), `- ` (removed, grey, struck) or `! ` (bug, red) takes the flow's change colour; the marker and its space are stripped. `-1` or `+x` (no space) is plain text.
- Table relations: a table header ending ` #` holds each row's key (the cell's first code span); one ending ` >` holds the keys the row links to (every code span). The marks are stripped. Clicking a related row lights the rows it links to and the rows linking to it, within the tab. A link to no key, a key declared twice, or two `#` columns in one table fails check.

## Example {#example}
````markdown
---
title: Upgrade credit fix
contract: 2
type: l2-adapter-simple-code-change
eyebrow: billing · TICKET-12 · 2026-11-23
summary: Promo→parent upgrade strands $24.50 of credit.
chips: billing-svc | 1 service | no migration
tabs: plan, questions
---
# Plan
## Context {#p-context}
`Upgrade` prorates the promo credit away.
```go services/sub/upgrade.go:212 before bug
credit := prorate(old, now)
```
## 01 Keep the credit {#p-01}
Pass the full credit through.
```go services/sub/upgrade.go:212 before bug
credit := prorate(old, now)
```
```go services/sub/upgrade.go:212 after
credit := old.Credit
```
# Open questions
```question q1
title: Refund or carry the credit?
context: Carry keeps it in-product; refund costs a payout.
- carry* Carry forward — applied to the next invoice
- refund Refund — payout today
```
````

## State {#state}
`X.state.json` beside the `.md` (`plan.md` → `plan.state.json`), written by `serve.py` and by agents: `answers.{qid}`, `challenges.{cid}`, `comments.{id}`. Row formats: l2-router `references/comments.md`.
