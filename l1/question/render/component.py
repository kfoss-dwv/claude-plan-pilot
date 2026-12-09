"""```question q4 fence: an answer card (radio options + textarea) saved to answers.q4 in the state file."""
import re

from plan_engine import esc, inline, markdown, rng

FENCE = "question"
VERSION = 1
ASSETS = []
COMPONENT = {"name": "Q/A boxes", "fence": FENCE,
             "write": "```` ```question q4 ```` with `title:`, `context:`, then `- value* Label — consequence` lines (`*` = recommended; no options = free text)",
             "renders": "answer card: radio options + textarea",
             "notes": "Saves to `answers.q4` in the state file; shows the agent's `review` and `applied` notes. \"Copy answers as text\" covers all cards."}

OPT = re.compile(r"^(\S+?)(\*?)\s+(.*?)(?:\s+(?:—|--)\s+(.*))?$")


def check(page, tok, args):
    line = tok.map[0] + 1
    qid = args[0] if args else ""
    if not re.fullmatch(r"q\d+", qid):
        page.err(line, f"question id {qid!r} should be q1, q2 …")
    if qid in page.qids:
        page.err(line, f"duplicate question id {qid}")
    elif qid in page.ids:
        page.err(line, f"question id {qid} is already a fold or tab id")
    page.qids.append(qid)
    page.ids.add(qid)
    keys, opts, rest = page.keyed(tok)
    if not keys.get("title", [""])[0]:
        page.err(line, f"question {qid}: needs a title: line")
    return {"qid": qid, "keys": keys, "opts": opts, "rest": rest}


def render(page, tok, q, cells=()):
    line = tok.map[0] + 1
    qid, keys, opts, rest = q["qid"], q["keys"], q["opts"], q["rest"]
    title = keys.get("title", ["", line])
    o = [f'<article class="q" data-q="{esc(qid)}" id="{esc(qid)}" data-md="{rng(tok)}">',
         f'<div class="q-top"><span class="qid">{esc(qid.upper())}</span>'
         f'<h3 class="q-title" data-md="{title[1]}-{title[1]}">{inline(title[0])}</h3><span class="state">Open</span></div>']
    if "context" in keys:
        c = keys["context"]
        o.append(f'<div class="ctx" data-md="{c[1]}-{c[1]}"><p>{inline(c[0])}</p></div>')
    after = bool(opts and rest and rest[0][1] > opts[-1][1])
    rest_html = (f'<div class="ctx" data-md="{rest[0][1]}-{rest[-1][1]}">{markdown(chr(10).join(r[0] for r in rest))}</div>'
                 if rest else "")
    if rest and not after:
        o.append(rest_html)
    if opts:
        o.append(f'<div class="opts" role="radiogroup" aria-label="{esc(qid.upper())} options">')
        recs = 0
        for text, ln in opts:
            m = OPT.match(text)
            if not m:
                page.err(ln, f"question {qid}: option should be `- value* Label — consequence`")
                continue
            val, rec, label, desc = m.groups()
            recs += bool(rec)
            rid = f"{qid}-{val}"
            o.append(f'<label class="opt" for="{esc(rid)}" data-md="{ln}-{ln}"><input type="radio" name="{esc(qid)}" id="{esc(rid)}" value="{esc(val)}">'
                     f'<span><span class="opt-label">{inline(label)}</span>{"<span class=rec>recommended</span>" if rec else ""}'
                     f'{f"<span class=opt-desc>{inline(desc)}</span>" if desc else ""}</span></label>')
        o.append("</div>")
        if after:
            o.append(rest_html)
        if not recs:
            page.warn(line, f"question {qid}: no option marked recommended (*)")
    ph = keys.get("placeholder", ["Answer or note"])[0]
    o.append(f'<textarea id="{esc(qid)}-note" placeholder="{esc(ph)}" aria-label="Answer to {esc(qid.upper())}"></textarea>')
    o.append('<div class="row"><div class="by"></div><span class="saved"></span></div></article>')
    return "\n".join(o)
