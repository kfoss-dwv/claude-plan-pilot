"""```ledger Title fence: `name | formula | value` rows as a named-step math table."""
from plan_engine import fence_lines, inline, rng

FENCE = "ledger"
VERSION = 1
ASSETS = []
COMPONENT = {"name": "Ledger", "fence": FENCE, "write": "```` ```ledger Today: prorated ```` rows `name | formula | value`; `!` prefix = total/bug, `=` = total/ok",
             "renders": "named-step math table", "notes": "Consecutive ledger fences sit side by side. Money, rates, dates."}


def check(page, tok, args):
    first = tok.map[0] + 2
    rows = []
    for i, ln in enumerate(fence_lines(tok)):
        if not ln.strip():
            continue
        cls = ""
        if ln[:1] in "!=":
            cls = "total bug" if ln[0] == "!" else "total ok"
            ln = ln[1:]
        cells = [c.strip() for c in ln.split("|")]
        if len(cells) != 3:
            page.err(first + i, "ledger row should be `name | formula | value`")
            cells = (cells + ["", "", ""])[:3]
        rows.append((cls, *cells, first + i))
    return rows


def render(page, tok, rows, cells=()):
    out = []
    for cls, name, f, val, n in rows:
        out.append(f'<tr{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} data-md="{n}-{n}">'
                   f'<td>{inline(name)}{f"<span class=f>{inline(f)}</span>" if f else ""}</td><td>{inline(val)}</td></tr>')
    title = " ".join(tok.info.split()[1:])
    return (f'<div class="ledger" data-md="{rng(tok)}">{f"<h3>{inline(title)}</h3>" if title else ""}'
            f'<table>{"".join(out)}</table></div>')
