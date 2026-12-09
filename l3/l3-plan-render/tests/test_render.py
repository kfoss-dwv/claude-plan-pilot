"""T1 golden renders · T2 data-md mapping + fidelity · T3 lint and contract cases."""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
import render  # noqa: E402
import fidelity  # noqa: E402

FIX = HERE / "fixtures"
GOLD = HERE / "golden"


def build(text, name="plan.md"):
    d = Path(tempfile.mkdtemp())
    p = d / name
    p.write_text(text)
    page = render.Page(p, text)
    return page, render.build(page)


HEAD = "---\ntitle: T plan\ncontract: 2\n---\n"


class T1Golden(unittest.TestCase):
    def test_fixtures_match_golden(self):
        for name in ("simple", "large"):
            src = FIX / name / "plan.md"
            page = render.Page(src, src.read_text())
            out = render.build(page)
            self.assertEqual(page.errors, [], name)
            gold = GOLD / f"{name}.html"
            if os.environ.get("UPDATE_GOLDEN") or not gold.exists():
                gold.write_text(out)
            self.assertEqual(out, gold.read_text(), f"{name}: render changed; rerun with UPDATE_GOLDEN=1 if intended")


class T2Mapping(unittest.TestCase):
    def test_fixtures_have_zero_deviations(self):
        for name in ("simple", "large"):
            src = FIX / name / "plan.md"
            out = Path(tempfile.mkdtemp()) / "index.html"
            out.write_text(render.build(render.Page(src, src.read_text())))
            res = fidelity.check(src, out)
            self.assertEqual(res["deviations"], 0, res)

    def test_data_md_points_at_source_lines(self):
        text = HEAD + "# Plan\n## Context {#p-c}\nGist line.\n\nBody para.\n"
        page, out = build(text)
        self.assertIn('<p data-md="9-9">Body para.</p>', out)
        self.assertRegex(out, r'<h2 data-md="6-6">Context</h2>')
        self.assertRegex(out, r'<p class="gist" data-md="7-7">Gist line.</p>')

    def test_chart_nodes_point_at_their_id_line(self):
        text = HEAD + '# Plan\n```flow\n{\n  "id": "f",\n  "nodes": [\n    { "id": "a", "name": "A" },\n    { "id": "b", "name": "B" }\n  ],\n  "edges": [{ "from": "a", "to": "b" }]\n}\n```\n'
        page, out = build(text)
        self.assertEqual(page.errors, [])
        self.assertIn('data-node="a" data-md="10-10"', out)
        self.assertIn('data-node="b" data-md="11-11"', out)
        self.assertIn('data-md="13-13"', out)       # the edge's line

    def test_pair_marks_changed_lines(self):
        text = HEAD + "# Plan\n```go a.go:1 before bug\nx := 1\ny := 2\n```\n```go a.go:1 after\nx := 1\ny := 3\n```\n"
        page, out = build(text)
        out = out.split('<div class="page">', 1)[1].split('id="plan-js"')[0]   # skip the CSS
        self.assertEqual(out.count("ln-bug"), 1)
        self.assertEqual(out.count("ln-add"), 1)
        self.assertIn('class="ln ln-bug" data-md="8-8">y := <span class="tk-num">2</span>', out)

    def test_code_is_coloured_per_line(self):
        st = {}
        self.assertEqual(render.highlight("go", "func F(s string) { // why", st),
                         '<span class="tk-kw">func</span> <span class="tk-fn">F</span>(s <span class="tk-ty">string</span>) { <span class="tk-com">// why</span>')
        self.assertEqual(render.highlight("go", "a := `x", st), 'a := <span class="tk-str">`</span><span class="tk-str">x</span>')
        self.assertEqual(render.highlight("go", "y` + 1", st), '<span class="tk-str">y`</span> + <span class="tk-num">1</span>')
        self.assertEqual(render.highlight("json", '{"k": "<v>"}', {}), '{<span class="tk-key">&quot;k&quot;</span>: <span class="tk-str">&quot;&lt;v&gt;&quot;</span>}')
        self.assertIsNone(render.hl_lang("text"))
        self.assertEqual(render.hl_lang("pseudo-golang"), "go")

    def test_before_without_bug_is_focus(self):
        page, out = build(HEAD + "# Plan\n```go a.go before\na\n```\n```go a.go after\nb\n```\n")
        self.assertIn("ln-focus", out)

    def test_html_block_is_sanitized(self):
        page, out = build(HEAD + '# Plan\n```html-block\n<div onclick="x()"><a href="javascript:alert(1)">a</a><script>bad()</script>ok</div>\n```\n')
        body = out.split('id="plan-js"')[0]
        self.assertNotIn("onclick", body)
        self.assertNotIn("javascript:", body)
        self.assertNotIn("bad()", body)
        self.assertIn("ok</div>", body)

    def test_raw_html_outside_fence_is_text(self):
        page, out = build(HEAD + "# Plan\n<b>hi</b>\n")
        self.assertIn("&lt;b&gt;hi&lt;/b&gt;", out)

    def test_tabs_order_from_front_matter(self):
        page, out = build("---\ntitle: T\ncontract: 2\ntabs: questions, plan\n---\n# Plan\nx\n# Open questions\ny\n")
        self.assertLess(out.index('id="tab-questions"'), out.index('id="tab-plan"'))


class Fuzzed(unittest.TestCase):
    """Regressions from the fuzz pass: none of these may raise, hang or escape their wrapper."""

    def test_non_string_caption_and_bad_shapes(self):
        for spec in ('{"id":"f","caption":5,"nodes":[{"id":"a","name":"A"}],"edges":[]}', '[1,2]',
                     '{"id":"f","nodes":[{"id":"a"},{"id":"a"}]}',
                     '{"id":"f","containers":[{"id":"c","row":200000}],"nodes":[{"id":"a","name":"A","container":"c"}]}'):
            build(HEAD + "# Plan\n```flow\n" + spec + "\n```\n")
        page, _ = build(HEAD + '# Plan\n```erd\n{"id":"e","tables":[{"name":"t","col":50000000,"cols":["a"]}]}\n```\n')
        self.assertTrue(page.errors)

    def test_crashing_component_is_an_error_not_a_crash(self):
        mod = render.ROUTES["files"].mod
        for hook in ("check", "render"):
            orig = getattr(mod, hook)
            setattr(mod, hook, lambda *a, **k: 1 / 0)
            try:
                page, out = build(HEAD + "# Plan\n```files\napp.py\n- x\n```\n## After\nstill here\n")
            finally:
                setattr(mod, hook, orig)
            self.assertTrue(any("component crashed: ZeroDivisionError" in e for e in page.errors), hook)
            self.assertIn('class="callout bug"', out)
            self.assertIn("still here", out)

    def test_html_block_cannot_escape_or_swallow(self):
        page, out = build(HEAD + "# Plan\n## A\ngist\n```html-block\n</div></details></section></div><textarea><iframe srcdoc=x></iframe><b>open\n```\n## B\nafter\n")
        body = out.split('<div class="page">', 1)[1].split("<script")[0]
        self.assertNotIn("<textarea", body)
        self.assertNotIn("<iframe", body)
        blk = body.split('<div class="html-block"', 1)[1].split('id="p-b"')[0]
        inner = blk.split("</div>", 1)[0]                     # up to the wrapper's own close
        self.assertNotIn("</details>", inner)                 # stray closers were dropped
        self.assertIn("</div></details></section>", blk)      # the fold still closes where it should
        page, out = build(HEAD + "# Plan\n```html-block\n<b>open\n```\n")
        self.assertIn("<b>open\n</b></div>", out)

    def test_state_json_cannot_break_out(self):
        d = Path(tempfile.mkdtemp())
        (d / "plan.md").write_text(HEAD + "# Plan\nx\n")
        (d / "plan.state.json").write_text('{"comments":{"c":{"text":"<!--<script></script>"}}}')
        out = render.build(render.Page(d / "plan.md", (d / "plan.md").read_text()))
        state = out.split('id="plan-state">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", state)

    def test_heading_attrs_follow_markdown_fences(self):
        page, out = build(HEAD + "# Plan\n```text\n```bash\n## inside {#zz}\n```\n## Real {#rr}\n")
        self.assertIn("## inside {#zz}", out)
        self.assertIn('id="rr"', out)

    def test_checked_items_and_trailing_question_text(self):
        page, out = build(HEAD + "# Plan\n- [x] done\n- [ ] todo\n# Open questions\n```question q1\ntitle: Pick\n- a* Alpha\ntrailing note\n```\n")
        self.assertIn('class="done"', out)
        self.assertLess(out.index('class="opts"'), out.index("trailing note"))

    def test_front_matter_placeholder_and_id_clash(self):
        self.assertTrue(build("---\ntitle: T\ncontract: 2\nsummary: TODO(plan)\n---\n# Plan\n")[0].errors)
        e = build(HEAD + "# Plan\n## A {#q1}\nx\n# Open questions\n```question q1\ntitle: T\n```\n")[0].errors
        self.assertTrue(any("already a fold or tab id" in x for x in e))


class T3Lint(unittest.TestCase):
    def errs(self, text):
        return build(text)[0].errors

    def test_requires_title_and_contract(self):
        e = self.errs("---\neyebrow: x\n---\n# Plan\n")
        self.assertTrue(any("title" in x for x in e) and any("contract" in x for x in e))

    def test_contract_mismatch(self):
        self.assertTrue(any("CONTRACT.md is contract" in x for x in self.errs("---\ntitle: T\ncontract: 99\n---\n# Plan\n")))

    def test_placeholder(self):
        self.assertTrue(any("TODO(plan)" in x for x in self.errs(HEAD + "# Plan\nTODO(plan) fill\n")))

    def test_bad_json_and_duplicate_spec_ids(self):
        e = self.errs(HEAD + '# Plan\n```flow\n{bad\n```\n```flow\n{"id":"a","nodes":[{"id":"n","name":"N"}],"edges":[]}\n```\n```flow\n{"id":"a","nodes":[{"id":"n","name":"N"}],"edges":[]}\n```\n')
        self.assertTrue(any("not valid JSON" in x for x in e))
        self.assertTrue(any("duplicate flow spec id" in x for x in e))

    def test_duplicate_qids_and_bad_options(self):
        e = self.errs(HEAD + "# Q\n```question q1\ntitle: A?\n- a* A — x\n```\n```question q1\ntitle: B?\n-\n```\n")
        self.assertTrue(any("duplicate question id q1" in x for x in e))

    def test_duplicate_fold_ids(self):
        self.assertTrue(any("duplicate id" in x for x in self.errs(HEAD + "# Plan\n## A {#p-x}\n## B {#p-x}\n")))

    def test_content_before_first_tab(self):
        self.assertTrue(any("before the first #" in x for x in self.errs(HEAD + "stray\n# Plan\n")))

    def test_tabs_mismatch(self):
        self.assertTrue(any("tabs:" in x for x in self.errs("---\ntitle: T\ncontract: 2\ntabs: plan, testing\n---\n# Plan\n")))

    def test_contract_md_is_itself_valid(self):
        p = render.SKILL / "CONTRACT.md"
        self.assertEqual(render.Page(p, p.read_text()) and self.errs(p.read_text()), [])

    def test_components_doc_is_current(self):
        self.assertTrue(render.COMPONENTS_DOC.exists(), "run render.py components --write")
        self.assertEqual(render.COMPONENTS_DOC.read_text(), render.components_md(),
                         "docs/COMPONENTS_AVAILABLE.md is stale; run render.py components --write")

    def test_every_routed_fence_is_listed(self):
        listed = render.COMPONENTS_DOC.read_text()             # CONTRACT.md points routed fences here
        for kind in render.ROUTES:
            self.assertIn(f"`{kind}", listed, kind)


FORK = ('# Plan\n```flow\n{"id": "f", "nodes": [{"id": "in", "shape": "start", "name": "In"}, {"id": "ok", "shape": "decision", "name": "Ok?"},'
        ' {"id": "a", "name": "A"}, {"id": "b", "name": "B"}, {"id": "end", "shape": "stop", "name": "200"}, {"id": "bad", "shape": "stop", "name": "400"},'
        ' {"id": "old", "name": "Old", "state": "removed"}],'
        ' "edges": [{"from": "in", "to": "ok"}, {"from": "ok", "to": "a"}, {"from": "ok", "to": "b"}, {"from": "ok", "to": "bad"},'
        ' {"from": "a", "to": "end"}, {"from": "b", "to": "end"}]}\n```\n# Testing\n'
        '| Test | Covers | Expect |\n|---|---|---|\n| T1 | f.bad | `400` |\n| T2 | f.via-a | 200 |\n\n## Coverage\nGist.\n\n')


class T4TestFlow(unittest.TestCase):
    def tf(self, out):
        return json.loads(re.search(r'<script type="application/json" class="tf-data">(.*?)</script>', out).group(1))

    def test_paths_rows_and_cells(self):
        page, out = build(HEAD + FORK + '```testflow f\nT1 bad\nT2 end via a\n```\n\n### a\nNote on **A**.\n\n### end\nAbove.\n\n---\n\nBelow.\n')
        self.assertEqual(page.errors, [])
        d = self.tf(out)
        self.assertEqual([t["path"] for t in d["tests"]], [["in", "ok", "bad"], ["in", "ok", "a", "end"]])
        self.assertEqual(d["tests"][0]["fields"], [["Covers", "f.bad"], ["Expect", "<code>400</code>"]])
        self.assertNotIn("old", d["nodes"])                       # removed nodes are not on any test path
        self.assertIn("2 tests · 2/2 stops covered", out)
        self.assertIn('id="f-tests-flow-ah"', out)                # its own svg ids, apart from the Plan figure's
        self.assertIn('<div class="tf-cell" data-cell="a"', out)
        self.assertIn("<strong>A</strong>", out)
        self.assertNotIn("<h3", out.split('class="testflow"')[1])  # the ### headings became cells
        self.assertRegex(out, r'tf-before">\n<p data-md="\d+-\d+">Above.</p>\n+</div>\n<hr data-md="\d+-\d+">\n<div class="tf-cell-body tf-after">\n<p data-md="\d+-\d+">Below.</p>')

    def test_test_code_is_tagged(self):
        page, out = build(HEAD + FORK + '```testflow f\nT1 bad\n```\n\n### bad\n```ts t/x.test.ts T1\nit("T1")\n```\n```ts t/y.ts T9\nx\n```\n')
        self.assertEqual(page.errors, [])
        self.assertIn('<div class="code-block" data-test="T1"', out)
        self.assertIn('<div class="loc">t/x.test.ts<span class="tag tag-test">T1</span>', out)
        self.assertIn('<div class="loc">t/y.ts T9</div>', out)      # T9 isn't on this flow: a plain locator

    def test_ambiguous_path_needs_via(self):
        e = build(HEAD + FORK + '```testflow f\nT2 end\n```\n')[0].errors
        self.assertTrue(any("2 paths reach end; add `via`" in x for x in e), e)

    def test_direct_path_needs_no_via(self):
        detour = ('# Plan\n```flow\n{"id": "d", "nodes": [{"id": "in", "shape": "start", "name": "In"}, {"id": "ok", "shape": "decision", "name": "Ok?"},'
                  ' {"id": "y", "name": "Retry"}, {"id": "end", "shape": "stop", "name": "200"}],'
                  ' "edges": [{"from": "in", "to": "ok"}, {"from": "ok", "to": "end"}, {"from": "ok", "to": "y"}, {"from": "y", "to": "end"}]}\n```\n'
                  '# Testing\n| Test | Covers |\n|---|---|\n| T1 | direct |\n| T2 | retry |\n\n## Coverage\nGist.\n\n')
        page, out = build(HEAD + detour + '```testflow d\nT1 end\nT2 end via y\n```\n')
        self.assertEqual(page.errors, [])
        self.assertEqual([t["path"] for t in self.tf(out)["tests"]], [["in", "ok", "end"], ["in", "ok", "y", "end"]])

    def test_unknown_node_flow_cell_and_line(self):
        self.assertTrue(any("nope is not a node" in x for x in build(HEAD + FORK + '```testflow f\nT1 nope\n```\n')[0].errors))
        self.assertTrue(any('no ```flow fence with "id": "g"' in x for x in build(HEAD + FORK + '```testflow g\nT1 bad\n```\n')[0].errors))
        self.assertTrue(any("### zz is not a node" in x for x in build(HEAD + FORK + '```testflow f\nT1 bad\n```\n\n### zz\nx\n')[0].errors))
        self.assertTrue(any("not `<test id> <end node>" in x for x in build(HEAD + FORK + '```testflow f\nT1\n```\n')[0].errors))

    def test_missing_row_warns(self):
        page, _ = build(HEAD + FORK + '```testflow f\nT9 bad\n```\n')
        self.assertEqual(page.errors, [])
        self.assertTrue(any("T9 has no table row" in w for w in page.warns))


REL = ("## M\nGist.\n\n| Metric | Alarm # | Note |\n|---|---|---|\n| `A` | `a-alarm` | x |\n| `B` | — | y |\n\n"
       "| Composite | Alarms > |\n|---|---|\n| `c` | `a-alarm`, `a-alarm` |\n")


class T5TableRelations(unittest.TestCase):
    def test_keys_links_and_stripped_marks(self):
        page, out = build(HEAD + REL)
        self.assertEqual(page.errors, [])
        self.assertIn('<th>Alarm</th>', out)
        self.assertIn('<th>Alarms</th>', out)
        self.assertNotRegex(out, r"<th>[^<]*(#|&gt;)</th>")
        self.assertRegex(out, r'<tr data-md="\d+-\d+" data-key="a-alarm">')
        self.assertRegex(out, r'<tr data-md="\d+-\d+" data-links="\[&quot;a-alarm&quot;\]">')   # deduped
        self.assertEqual(len(re.findall(r"<tr [^>]*data-key=", out)), 1)                        # `—` leaves B unkeyed

    def test_plain_tables_unchanged(self):
        _, out = build(HEAD + "## M\nGist.\n\n| Test | Expect |\n|---|---|\n| T1 | `x` |\n")
        self.assertEqual(re.findall(r"<tr [^>]*data-(?:key|links)=", out), [])

    def test_lint(self):
        self.assertTrue(any("`zz` links to no row" in x for x in build(HEAD + REL.replace("`a-alarm`, `a-alarm`", "`zz`"))[0].errors))
        self.assertTrue(any("key `a-alarm` is also declared" in x for x in build(HEAD + REL.replace("| `B` | — |", "| `B` | `a-alarm` |"))[0].errors))
        self.assertTrue(any("two `#` columns" in x for x in build(HEAD + REL.replace("| Note |", "| Note # |"))[0].errors))


class T5FlowNotes(unittest.TestCase):
    PLAN = FORK.split("# Testing")[0]

    def test_notes_hide_until_the_viewer(self):
        page, out = build(HEAD + self.PLAN + '\n### a\nWhat **A** does.\n\n```pseudo-go\nx := a()\n```\n\n### end\nDone.\n')
        self.assertEqual(page.errors, [])
        host = out.split('<div class="flownotes" data-flow="f">')[1]
        self.assertIn('<div class="fn-notes" hidden>', host)
        self.assertIn('<div class="tf-cell" data-cell="a"', host)
        self.assertIn("<strong>A</strong>", host)
        self.assertNotIn("<h3", host)                              # the ### headings became notes
        d = json.loads(re.search(r'class="fn-data">(.*?)</script>', out).group(1))
        self.assertEqual(d["notes"], ["a", "end"])
        self.assertEqual(d["nodes"]["ok"], {"name": "Ok?", "sub": [], "shape": "decision"})

    def test_plain_flow_and_unknown_node(self):
        self.assertNotIn('class="flownotes"', build(HEAD + self.PLAN)[1])
        e = build(HEAD + self.PLAN + '\n### zz\nx\n')[0].errors
        self.assertTrue(any("flow f: ### zz is not a node of flow f" in x for x in e), e)


if __name__ == "__main__":
    unittest.main()
