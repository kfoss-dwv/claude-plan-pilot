#!/usr/bin/env python3
"""One-shot: rewrite before/after flow specs (contract 1) as single-figure specs (contract 2).

Usage:
  migrate_flow_views.py PATH...            dry run: list what would change
  migrate_flow_views.py --write PATH...    apply

PATH is a .md file, a flow-spec .json, or a folder (walked for both). Each ```flow fence (or .json
spec) becomes what `flow.py --view diff` drew: `"only"` goes (an item only the proposal has gets
`"state": "new"`, one only today has `"state": "removed"`, unless it already has a state); a per-view
`state` / `label` / `sub` / `desc` dict becomes its "after" value (else its "before"); `"views"` goes.
A .md whose front matter says `contract: 1` gets `contract: 2`.

Lines are edited in place where possible so the spec keeps its layout; when that can't reproduce the
migrated spec exactly, the fence is re-written one key / one item per line. Comments in a plan's
.state.json keep their old line numbers, so plans with open comments are listed. Stdlib only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

LISTS = ("nodes", "edges", "containers", "groups")
FENCE = re.compile(r"^(`{3,}|~{3,})\s*(\S*)")
ONLY = re.compile(r'"only"\s*:\s*"(before|after)"')


def migrate(spec):
    """The single-figure spec and how many items changed. Never mutates the input."""
    spec = json.loads(json.dumps(spec))
    changed = 0
    for key in LISTS:
        for item in spec.get(key) or []:
            if not isinstance(item, dict):
                continue
            before = dict(item)
            only = item.pop("only", None)
            for k in ("state", "label", "sub"):
                if isinstance(item.get(k), dict):              # the diff view showed the proposal's value
                    v = item[k].get("after") or item[k].get("before")
                    if v:
                        item[k] = v
                    else:
                        item.pop(k)
            if only == "before":                               # today only: off every proposed path, whatever its state
                item["state"] = "removed"
            elif only == "after" and not item.get("state"):
                item["state"] = "new"
            changed += item != before
    if "views" in spec:
        spec.pop("views")
        changed += 1
    if isinstance(spec.get("desc"), dict):
        spec["desc"] = spec["desc"].get("after") or spec["desc"].get("before") or ""
        changed += 1
    return spec, changed


def needs(spec):
    return isinstance(spec, dict) and migrate(spec)[1] > 0


# ---------- text: edit lines in place, else re-write the fence ----------

def item_line(line, inner):
    """A one-line `{...}` item (optionally followed by a comma) re-dumped after migration, same brace spacing."""
    m = re.match(r"^(\s*)(\{.*\})(\s*,?\s*)$", line)
    if not m:
        return None
    try:
        item = json.loads(m.group(2))
    except ValueError:
        return None
    wrapped, _ = migrate({"nodes": [item]})
    body = json.dumps(wrapped["nodes"][0], ensure_ascii=False)
    if inner:
        body = "{ " + body[1:-1] + " }"
    return m.group(1) + body + m.group(3)


DICT_KEY = re.compile(r'"(state|label|sub)"\s*:\s*\{')
TOP_DICT = re.compile(r'^(\s*)"(desc|views)"\s*:\s*\{')
ONE_LINE = re.compile(r"^\s*\{.*\}\s*,?\s*$")


def block_end(lines, i):
    """Index of the line that closes the brace opened on lines[i] (strings respected)."""
    depth, quoted, esc = 0, False, False
    for k in range(i, len(lines)):
        for ch in lines[k]:
            if quoted:
                esc, quoted = (False, quoted) if esc else (ch == "\\", ch != '"')
            elif ch == '"':
                quoted = True
            elif ch in "{[":
                depth += 1
            elif ch in "}]":
                depth -= 1
                if depth == 0:
                    return k
    return None


def drop(out, i, had_comma):
    """Remove out[i]; when it was the last key, the key above it loses its comma."""
    out[i] = None
    if not had_comma:
        k = i - 1
        while k >= 0 and out[k] is None:
            k -= 1
        out[k] = re.sub(r",\s*$", "", out[k])


def in_place(lines):
    """Line edits: one-line items re-dumped, a lone `"only"` key swapped for a state or dropped, a top-level
    `desc` / `views` dict collapsed or dropped. None when a per-view dict spans lines inside an item."""
    out = list(lines)
    i = 0
    while i < len(lines):
        ln = lines[i]
        top = TOP_DICT.match(ln)
        if top:
            end = block_end(lines, i)
            if end is None:
                return None
            raw = "\n".join(lines[i:end + 1]).strip().rstrip(",")
            try:
                val = json.loads("{" + raw + "}")[top.group(2)]
            except ValueError:
                return None
            comma = lines[end].rstrip().endswith(",")
            for k in range(i + 1, end + 1):
                out[k] = None
            if top.group(2) == "views":
                drop(out, i, comma)
            else:
                text = val.get("after") or val.get("before") or ""
                out[i] = f'{top.group(1)}"desc": {json.dumps(text, ensure_ascii=False)}{"," if comma else ""}'
            i = end + 1
            continue
        if ONLY.search(ln) or DICT_KEY.search(ln):
            if ONE_LINE.match(ln):
                new = item_line(ln, "{ " in ln)
                if new is None:
                    return None
                out[i] = new
                i += 1
                continue
            m = re.match(r'^(\s*)"only"\s*:\s*"(before|after)"(\s*,?)\s*$', ln)
            if not m:
                return None                                    # a per-view dict over several lines
            ind = len(m.group(1))
            lo = i
            while lo > 0 and not (lines[lo - 1].strip().startswith("{") and len(lines[lo - 1]) - len(lines[lo - 1].lstrip()) < ind):
                lo -= 1
            hi = i
            while hi + 1 < len(lines) and not (lines[hi + 1].strip().startswith("}") and len(lines[hi + 1]) - len(lines[hi + 1].lstrip()) < ind):
                hi += 1
            has_state = any(re.match(r'^\s*"state"\s*:', lines[k]) and len(lines[k]) - len(lines[k].lstrip()) == ind
                            for k in range(lo, hi + 1))
            if has_state:
                drop(out, i, bool(m.group(3).strip()))
            else:
                out[i] = f'{m.group(1)}"state": "{ {"after": "new", "before": "removed"}[m.group(2)] }"{m.group(3)}'
        i += 1
    return [ln for ln in out if ln is not None]


def dump(spec):
    """House style: one top-level key per line, one list item per line."""
    rows = []
    for k, v in spec.items():
        if k in LISTS and isinstance(v, list):
            items = ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in v)
            rows.append(f' {json.dumps(k)}: [\n{items}\n ]')
        else:
            rows.append(f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}")
    return "{\n" + ",\n".join(rows) + "\n}"


def rewrite(lines):
    """(new lines, items changed, how) for one spec's text."""
    spec = json.loads("\n".join(lines))
    want, n = migrate(spec)
    edited = in_place(lines)
    if edited is not None:
        try:
            if json.loads("\n".join(edited)) == want:
                return edited, n, "in place"
        except ValueError:
            pass
    return dump(want).split("\n"), n, "re-written"


# ---------- files ----------

def md_file(path):
    lines = path.read_text().split("\n")
    out, i, notes = [], 0, []
    front_end = None
    if lines and lines[0].strip() == "---":
        front_end = next((k for k in range(1, len(lines)) if lines[k].strip() == "---"), None)
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        mark = m.group(1)
        j = i + 1
        while j < len(lines) and not (lines[j].startswith(mark[0] * len(mark)) and not lines[j].strip(mark[0]).strip()):
            j += 1
        body = lines[i + 1:j]
        if mark == "```" and m.group(2) == "flow":
            try:
                spec = json.loads("\n".join(body))
            except ValueError:
                spec = None
            if needs(spec):
                body, n, how = rewrite(body)
                notes.append(f"flow {spec.get('id', '?')} at line {i + 1}: {n} item(s), {how}")
        out += [lines[i], *body] + ([lines[j]] if j < len(lines) else [])
        i = j + 1
    if front_end:
        for k in range(1, front_end):
            if re.match(r"^contract:\s*1\s*$", out[k]):
                out[k] = "contract: 2"
                notes.append("contract: 1 -> 2")
    return "\n".join(out), notes


def json_file(path):
    try:
        spec = json.loads(path.read_text())
    except ValueError:
        return None, []
    if not needs(spec):
        return None, []
    lines, n, how = rewrite(path.read_text().rstrip("\n").split("\n"))
    return "\n".join(lines) + "\n", [f"spec {spec.get('id', '?')}: {n} item(s), {how}"]


def open_comments(md):
    st = md.with_suffix(".state.json")
    try:
        rows = (json.loads(st.read_text()).get("comments") or {}).values() if st.exists() else []
    except ValueError:
        return 0
    return sum(1 for c in rows if isinstance(c, dict) and c.get("status", "open") == "open")


def targets(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(x for x in p.rglob("*") if x.suffix in (".md", ".json") and x.is_file()
                              and "node_modules" not in x.parts and not x.name.endswith(".state.json"))
        elif p.is_file():
            yield p
        else:
            sys.exit(f"migrate_flow_views.py: {p} not found")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--write", action="store_true", help="apply (default: dry run)")
    a = ap.parse_args(argv)
    touched = 0
    for p in targets(a.paths):
        if p.suffix == ".md":
            new, notes = md_file(p)
            changed = notes and new != p.read_text()
        else:
            new, notes = json_file(p)
            changed = bool(new)
        if not changed:
            continue
        touched += 1
        oc = open_comments(p) if p.suffix == ".md" else 0
        print(f"{p}" + (f"  [{oc} open comment(s): line numbers may shift]" if oc else ""))
        for n in notes:
            print(f"  {n}")
        if a.write:
            p.write_text(new)
    print(f"{touched} file(s) {'migrated' if a.write else 'would change (dry run; --write to apply)'}")


if __name__ == "__main__":
    main()
