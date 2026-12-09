"""```html-block file.html fence: a sanitized .html file beside the plan (or a tiny inline body), inserted as is."""
import html
import re
from collections import Counter
from html.parser import HTMLParser

from plan_engine import esc, fence_lines, rng

FENCE = "html-block"
VERSION = 2
ASSETS = []
COMPONENT = {"name": "html-block", "fence": FENCE,
             "write": "```` ```html-block files-tree.html ```` with an empty body: an `.html` file beside the `.md` (an inline body still renders, for tiny blocks)",
             "renders": "the file inserted in a wrapper that carries `data-md` and `data-src`; saving the file rebuilds the served page",
             "notes": "For one-off visuals. Put the CSS in a `<style>` element in the file: it applies to the whole page, so prefix every class (`.tl-…`), and colour with plan.css tokens (`--new`, `--bug`, `--ok`, `--warn`, `--muted`, `--line`, `--surface`, their `-soft` pairs) so dark mode works. In a linked file, check fails on an unclosed tag and warns per `style=`; an inline body is not linted. `<script>`, `on*`, `javascript:` URLs and `iframe`/`form`/`textarea`/`link`/`meta`/SVG `animate` are stripped; svg ids are page-wide. Comments anchor to the whole block. A plain ```` ```html ```` fence still shows HTML as code. Reused a lot? Promote it to an L1 component."}

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
OPTIONAL_END = {"p", "li", "dt", "dd", "tr", "td", "th", "thead", "tbody", "tfoot", "option", "optgroup", "colgroup", "caption", "rt", "rp"}


class Sanitizer(HTMLParser):
    """Keeps an html-block inside its wrapper: drops scripts, handlers, javascript: URLs and
    elements that navigate, embed or swallow the page; closes what it opens, ignores stray closers."""
    URL_ATTRS = {"href", "src", "action", "formaction", "xlink:href", "srcset", "poster", "data", "background"}
    DROP_ALL = {"script"}                                   # tag and content
    DROP_TAG = {"iframe", "frame", "frameset", "object", "embed", "base", "meta", "link", "form", "textarea",
                "plaintext", "xmp", "noscript", "noembed", "title", "portal", "animate", "set",
                "animatemotion", "animatetransform", "html", "head", "body"}
    VOID = {"area", "br", "col", "hr", "img", "input", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out, self.skip, self.dropped, self.open = [], 0, Counter(), []

    def tag(self, tag, attrs, close=""):
        keep = []
        for k, v in attrs:
            val = re.sub(r"[\s\x00-\x1f]", "", v or "").lower()
            if k.startswith("on") or k == "srcdoc" or (k in self.URL_ATTRS and val.startswith(("javascript:", "vbscript:", "data:text/html"))):
                self.dropped[f"{k}="] += 1
                continue
            keep.append(f" {k}" if v is None else f' {k}="{esc(v)}"')
        return f"<{tag}{''.join(keep)}{close}>"

    def handle_starttag(self, tag, attrs):
        if tag in self.DROP_ALL:
            self.skip += 1
            self.dropped[f"<{tag}>"] += 1
        elif self.skip:
            return
        elif tag in self.DROP_TAG and not (tag == "title" and "svg" in self.open):   # an svg <title> is a tooltip
            self.dropped[f"<{tag}>"] += 1
        else:
            self.out.append(self.tag(tag, attrs))
            if tag not in self.VOID:
                self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        if self.skip or tag in self.DROP_ALL or tag in self.DROP_TAG:
            return
        self.out.append(self.tag(tag, attrs, "/"))

    def handle_endtag(self, tag):
        if tag in self.DROP_ALL:
            self.skip = max(0, self.skip - 1)
        elif self.skip or tag not in self.open:
            return                                          # stray closer: would escape the wrapper
        else:
            while self.open:
                t = self.open.pop()
                self.out.append(f"</{t}>")
                if t == tag:
                    break

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d if self.open and self.open[-1] in ("style",) else html.escape(html.unescape(d), quote=False)
                            if "<" in d else d)

    def handle_entityref(self, name):
        if not self.skip:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.skip:
            self.out.append(f"&#{name};")

    def close(self):
        super().close()
        self.out += [f"</{t}>" for t in reversed(self.open)]
        self.open = []


def sanitize(raw):
    s = Sanitizer()
    s.feed(raw)
    s.close()
    return "".join(s.out), s.dropped


class Lint(HTMLParser):
    """Unclosed and stray tags, and every inline style= attribute, with the file line they sit on."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open, self.problems, self.styles = [], [], []

    def handle_starttag(self, tag, attrs):
        if any(k == "style" for k, _ in attrs):
            self.styles.append(self.getpos()[0])
        if tag not in VOID:
            self.open.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        if any(k == "style" for k, _ in attrs):
            self.styles.append(self.getpos()[0])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not any(t == tag for t, _ in self.open):
            self.problems.append((self.getpos()[0], f"stray </{tag}>"))
            return
        while self.open:
            t, ln = self.open.pop()
            if t == tag:
                break
            if t not in OPTIONAL_END:
                self.problems.append((ln, f"<{t}> is never closed"))

    def finish(self):
        self.close()
        self.problems += [(ln, f"<{t}> is never closed") for t, ln in self.open if t not in OPTIONAL_END]
        return sorted(self.problems)


def check(page, tok, args):
    line = tok.map[0] + 1
    if not args:
        return {"raw": tok.content, "src": None}
    src = args[0]
    path = (page.path.parent / src).resolve()
    if page.path.parent.resolve() not in path.parents:
        page.err(line, f"html-block: {src} must sit in the plan's folder (a path relative to the .md, no ..)")
        return None
    if fence_lines(tok):
        page.err(line, f"html-block {src}: the fence body must be empty when it links a file; put the markup in {src}")
        return None
    if not path.is_file():
        page.err(line, f"html-block: {src} not found beside {page.path.name}")
        return None
    try:
        raw = path.read_text()
    except (OSError, UnicodeDecodeError) as e:
        page.err(line, f"html-block: can't read {src} ({e})")
        return None
    page.deps.append(path)
    lint = Lint()
    lint.feed(raw)
    for n, msg in lint.finish():
        page.err(line, f"html-block {src}:{n}: {msg}")
    for n in lint.styles:
        page.warn(line, f"html-block {src}:{n}: inline style=; use a class")
    return {"raw": raw, "src": src}


def render(page, tok, block, cells=()):
    clean, dropped = sanitize(block["raw"])
    if dropped:
        what = ", ".join(f"{n}× {k}" for k, n in dropped.most_common())
        page.warn(tok.map[0] + 1, f"html-block: dropped {what} (scripts, handlers, javascript: URLs and tags that embed or navigate)")
    src = f' data-src="{esc(block["src"])}"' if block["src"] else ""
    return f'<div class="html-block" data-md="{rng(tok)}"{src}>{clean}</div>'

