"""```challenge c1 fence: a claim against the plan, its argument, a status select and a reply box."""
import re

from plan_engine import esc, inline, markdown, rng

FENCE = "challenge"
VERSION = 1
ASSETS = []
COMPONENT = {"name": "Challenge cards", "fence": FENCE, "write": "```` ```challenge c1 ```` with `title:` (the claim), then the argument as markdown",
             "renders": "claim + argument + status select + reply", "notes": "Same storage and review flow as Q/A boxes (`challenges.c1`)."}

STATUSES = (("open", "Open"), ("discussing", "Discussing"), ("accepted", "Accepted"), ("changed", "Plan changed"), ("rejected", "Rejected"))


def check(page, tok, args):
    line = tok.map[0] + 1
    cid = args[0] if args else ""
    if not re.fullmatch(r"c\d+", cid):
        page.err(line, f"challenge id {cid!r} should be c1, c2 …")
    if cid in page.cids:
        page.err(line, f"duplicate challenge id {cid}")
    elif cid in page.ids:
        page.err(line, f"challenge id {cid} is already a fold or tab id")
    page.cids.append(cid)
    page.ids.add(cid)
    keys, opts, rest = page.keyed(tok)
    if not keys.get("title", [""])[0]:
        page.err(line, f"challenge {cid}: needs a title: line")
    return {"cid": cid, "keys": keys, "opts": opts, "rest": rest}


def render(page, tok, c, cells=()):
    line = tok.map[0] + 1
    cid, keys, opts, rest = c["cid"], c["keys"], c["opts"], c["rest"]
    title = keys.get("title", ["", line])
    body = opts and [(f"- {t}", ln) for t, ln in opts] or []
    body = body + rest
    arg = (f'<div class="arg" data-md="{body[0][1]}-{body[-1][1]}">{markdown(chr(10).join(b[0] for b in body))}</div>'
           if body else "")
    status = "".join(f'<option value="{v}">{label}</option>' for v, label in STATUSES)
    return (f'<article class="challenge" data-c="{esc(cid)}" id="{esc(cid)}" data-status="open" data-md="{rng(tok)}">'
            f'<div class="q-top"><span class="cid">{esc(cid.upper())}</span><h3 class="q-title" data-md="{title[1]}-{title[1]}">'
            f'{inline(title[0])}</h3><span class="pill" data-s="open">Open</span></div>{arg}'
            f'<div class="resp"><div class="resp-head"><h3>Response</h3><label class="muted" for="{esc(cid)}-status">Status '
            f'<select id="{esc(cid)}-status">{status}</select></label></div>'
            f'<textarea id="{esc(cid)}-note" placeholder="Your reply" aria-label="Reply to {esc(cid.upper())}"></textarea>'
            f'<div class="row"><div class="by"></div><span class="saved"></span></div></div></article>')
