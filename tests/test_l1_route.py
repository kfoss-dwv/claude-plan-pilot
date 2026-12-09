"""L1 components: every route loads, exports its contract, ships its assets; the generated table is current."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "l3/l3-plan-render/scripts"))
import render  # noqa: E402


class Routes(unittest.TestCase):
    def test_every_route_loads_and_exports(self):
        self.assertEqual(set(render.ROUTES), set(render.route.ROUTES))
        for word, r in render.ROUTES.items():
            m = r.mod
            self.assertEqual(m.FENCE, word, word)
            self.assertIsInstance(m.VERSION, int, word)
            self.assertTrue(callable(m.check) and callable(m.render), word)
            rows = m.COMPONENT if isinstance(m.COMPONENT, list) else [m.COMPONENT]
            self.assertTrue(any(row.get("fence") == word for row in rows), f"{word}: no COMPONENT row names its fence")
            for p in r.assets():
                self.assertTrue(p.is_file(), f"{word}: missing asset {p}")
            if r.draw:
                self.assertTrue(r.draw.is_file() and m.DRAW is not None, f"{word}: draw script")

    def test_one_draw_module_per_script(self):
        self.assertIs(render.ROUTES["flow"].mod.DRAW, render.ROUTES["testflow"].mod.DRAW)

    def test_deps_exist(self):
        for p in render.route.deps():
            self.assertTrue(p.is_file(), p)

    def test_engine_names_no_fence(self):
        src = Path(render.__file__).read_text()
        for word in render.ROUTES:
            self.assertNotIn(f'"{word}"', src, word)

    def test_components_doc_is_current(self):
        self.assertEqual(render.COMPONENTS_DOC.read_text(), render.components_md(),
                         "run: python3 l3/l3-plan-render/scripts/render.py components --write")


if __name__ == "__main__":
    unittest.main()
