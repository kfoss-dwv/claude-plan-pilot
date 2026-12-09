"""Every doc under docs/ is contract format and passes render.py check (Bugbot rule 6, locally)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "l3/l3-plan-render/scripts"))
import render  # noqa: E402


class Docs(unittest.TestCase):
    def test_every_doc_checks_clean(self):
        docs = sorted((ROOT / "docs").rglob("*.md"))
        self.assertTrue(docs)
        for p in docs:
            page = render.Page(p, p.read_text())
            render.build(page)
            self.assertEqual(page.errors, [], str(p.relative_to(ROOT)))

    def test_every_skill_has_docs(self):
        skills = sorted(ROOT.glob("l[0-3]/l[0-3]-*/SKILL.md")) + sorted(ROOT.glob("l1/*/draw/SKILL.md"))
        self.assertTrue(any("/draw/" in str(s) for s in skills))
        for skill in skills:
            name = re.search(r"^name:\s*(\S+)", skill.read_text(), flags=re.M).group(1)   # draw/ skills keep their l1-* name
            level = skill.relative_to(ROOT).parts[0]
            for suffix in ("", "-init"):
                self.assertTrue((ROOT / "docs/levels" / level / name / f"{name}{suffix}.md").exists(), f"{name}{suffix}")

    def test_l1_components_doc(self):
        self.assertTrue((ROOT / "docs/levels/l1/l1-components.md").exists())


if __name__ == "__main__":
    unittest.main()
