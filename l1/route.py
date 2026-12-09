"""Fence word -> L1 component. The only place a fence word exists; render.py looks words up here.

A route names the component's `render` folder (it holds component.py), the `draw` script it calls
(flow and erd have one), and two flags the engine handles generically:
  notes  every `###` section after the fence, to the fold's end, is handed to render() as cells
  group  a run of these fences is wrapped in one <div class="<group>">
Adding a component = a folder under l1/ plus one line in ROUTES. Stdlib only.
"""
import importlib.util
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent

ROUTES = {
    "flow":       {"render": "flow/render",       "draw": "flow/draw/scripts/flow.py", "notes": True},
    "erd":        {"render": "erd/render",        "draw": "erd/draw/scripts/erd.py"},
    "testflow":   {"render": "testflow/render",   "draw": "flow/draw/scripts/flow.py", "notes": True},
    "files":      {"render": "files/render"},
    "filetree":   {"render": "filetree/render"},
    "question":   {"render": "question/render",   "group": "cards"},
    "challenge":  {"render": "challenge/render",  "group": "cards"},
    "ledger":     {"render": "ledger/render",     "group": "ledgers"},
    "html-block": {"render": "html-block/render"},
}


@dataclass
class Route:
    kind: str
    mod: object
    folder: Path
    draw: Path = None
    notes: bool = False
    group: str = ""

    def assets(self):
        """The component's own ASSETS, then its draw script's css: the files the page inlines."""
        own = [self.folder / a for a in getattr(self.mod, "ASSETS", [])]
        drawn = sorted((self.draw.parents[1] / "assets").glob("*.css")) if self.draw else []
        return own + drawn


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_all():
    """{word: Route}, each component.py imported once; a draw script shared by two routes loads once."""
    draws, out = {}, {}
    for kind, r in ROUTES.items():
        folder = HERE / r["render"]
        mod = _load(f"pp_l1_{kind.replace('-', '_')}", folder / "component.py")
        draw = HERE / r["draw"] if r.get("draw") else None
        if draw and draw not in draws:
            draws[draw] = _load(f"pp_draw_{draw.stem}", draw)
        mod.DRAW = draws.get(draw)
        out[kind] = Route(kind, mod, folder, draw, bool(r.get("notes")), r.get("group", ""))
    return out


def deps():
    """Every file a routed render reads: serve.py rebuilds a page when one is newer than it."""
    files = [Path(__file__)]
    for r in ROUTES.values():
        folder = HERE / r["render"]
        files.append(folder / "component.py")
        files += sorted(p for p in (folder / "assets").glob("*") if p.is_file())
        if r.get("draw"):
            draw = HERE / r["draw"]
            files += [draw, *sorted((draw.parents[1] / "assets").glob("*.css"))]
    return list(dict.fromkeys(files))
