"""bin/plan-pilot: name resolution, ls, open, kill's pid check + confirmation, browse listings, install.

Runs against a temp CLAUDE_PLAN_PILOT_HOME and HOME, so the real registry and ~/.local/bin are never touched;
the only processes signalled are sleepers and a throwaway server this file starts.
"""
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SANDBOX = Path(tempfile.mkdtemp())
os.environ["CLAUDE_PLAN_PILOT_HOME"] = str(SANDBOX / "registry")     # before serve.py is imported

loader = SourceFileLoader("plan_pilot_cli", str(ROOT / "bin/plan-pilot"))
cli = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(cli)
serve = sys.modules["serve"]
SERVE_ARGV = ["/x/l3/l3-plan-render/scripts/serve.py", "start", "/x/plan"]     # the shape a real server's ps line has


def tearDownModule():
    shutil.rmtree(SANDBOX, ignore_errors=True)


def iso(ago):
    return (datetime.now(timezone.utc) - ago).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Base(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(dir=SANDBOX)).resolve()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.home = self.d / "home"
        self.reg = self.d / "registry"
        self.home.mkdir()
        for target, attr, value in ((serve, "HOME", self.reg), (serve, "PORTS", self.reg / "ports.json")):
            p = mock.patch.object(target, attr, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"HOME": str(self.home), "CLAUDE_PLAN_PILOT_HOME": str(self.reg)})  # env reaches serve's child
        p.start()
        self.addCleanup(p.stop)
        self.root = self.home / "github/claude-plans"
        self.opened = []
        real_run = subprocess.run

        def run(cmd, *a, **k):                      # never open a real browser
            if cmd[:2] == ["open", "-a"]:
                self.opened.append(cmd)
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return real_run(cmd, *a, **k)
        p = mock.patch.object(cli.subprocess, "run", run)
        p.start()
        self.addCleanup(p.stop)

    def plan(self, rel):
        d = self.root / rel
        d.mkdir(parents=True, exist_ok=True)
        (d / "plan.md").write_text("---\ntitle: t\n---\n")
        return d.resolve()

    def sleeper(self, argv=SERVE_ARGV):
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", *argv])
        threading.Thread(target=proc.wait, daemon=True).start()   # reap it so pid_alive sees it go
        self.addCleanup(proc.kill)
        return proc

    def register(self, rows):
        self.reg.mkdir(parents=True, exist_ok=True)
        (self.reg / "ports.json").write_text(json.dumps(rows))

    def out(self, fn, *a):
        buf = io.StringIO()
        with redirect_stdout(buf):
            fn(*a)
        return buf.getvalue()


class Resolve(Base):
    def test_plans_root_default_and_settings(self):
        self.assertEqual(cli.plans_root(), (self.home / "github/claude-plans").resolve())
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text(json.dumps(
            {"pluginConfigs": {cli.PLUGIN: {"options": {"plans_root": "~/elsewhere"}}}}))
        self.assertEqual(cli.plans_root(), (self.home / "elsewhere").resolve())

    def test_path_feature_plan_and_bare_name(self):
        a = self.plan("feat/alpha")
        legacy = self.plan("old/plan-pilot/beta")
        self.assertEqual(cli.plan_dir(str(a)), a)
        self.assertEqual(cli.plan_dir("feat/alpha"), a)
        self.assertEqual(cli.plan_dir("alpha"), a)
        self.assertEqual(cli.plan_dir("beta"), legacy)
        self.assertEqual(cli.plan_dir("old/beta"), legacy, "feature/plan falls back to the older layout")

    def test_missing_paths_are_not_joined_under_root(self):
        for arg in ("~/nope", "./nope", "/nope/x"):
            with self.assertRaises(SystemExit) as e:
                cli.plan_dir(arg)
            self.assertIn("not found", e.exception.code)
            self.assertNotIn("claude-plans", e.exception.code)
        with self.assertRaises(SystemExit) as e:
            cli.plan_dir("feat/nope")
        self.assertIn("no plan at", e.exception.code)

    def test_bare_name_zero_or_many_exits(self):
        self.plan("f1/dup")
        self.plan("f2/dup")
        with self.assertRaises(SystemExit) as e:
            cli.plan_dir("dup")
        self.assertIn("2 plans named dup", e.exception.code)
        self.assertIn("f1/dup", e.exception.code)
        with self.assertRaises(SystemExit) as e:
            cli.plan_dir("nope")
        self.assertIn("0 plans named nope", e.exception.code)

    def test_bare_name_skips_hidden_and_node_modules(self):
        a = self.plan("feat/gamma")
        self.plan(".trash/gamma")
        self.plan("feat/node_modules/gamma")
        self.assertEqual(cli.plan_dir("gamma"), a)


class Ls(Base):
    def test_age(self):
        now = datetime(2026, 12, 4, tzinfo=timezone.utc)
        self.assertEqual(cli.age("2026-11-29T00:00:00.000Z", now), "5d")
        self.assertEqual(cli.age("2026-12-03T21:30:00.000Z", now), "2h")
        self.assertEqual(cli.age("2026-12-03T23:35:00.000Z", now), "25m")
        self.assertEqual(cli.age("2026-12-03T23:59:50.000Z", now), "0m")
        self.assertEqual(cli.age("2026-12-03T22:00:00", now), "2h", "naive is UTC")
        self.assertEqual(cli.age("garbage", now), "?")

    def test_duration(self):
        self.assertEqual([cli.duration(s) for s in ("3d", "2h", "25m")], [3 * 86400, 7200, 1500])
        with self.assertRaises(Exception):
            cli.duration("3 days")

    def test_label_of_root_itself(self):
        root = self.root.resolve()
        self.assertEqual(cli.label(str(root), root), ("other", root.name))

    def test_grouping_columns_and_other(self):
        root = self.root.resolve()
        rows = {"8803": {"plan": str(self.home / "github/claude-plan-pilot/docs/l2/l2-router"), "started": iso(timedelta(days=1))},
                "8792": {"plan": str(root / "user-verification/b"), "started": iso(timedelta(hours=2))},
                "8791": {"plan": str(root / "user-verification/plan-pilot/kids-vpc-endpoint"), "started": iso(timedelta(days=5))},
                "8795": {"plan": str(root / "alpha/x"), "started": iso(timedelta(minutes=25))}}
        lines = cli.ls_lines(rows, root)
        self.assertEqual([l for l in lines if not l.startswith(" ")], ["alpha", "user-verification", "other"])
        self.assertEqual(lines[1].split(), ["ID", "NAME", "AGE", "URL", "PATH"])
        self.assertEqual(sum(l.split()[:1] == ["ID"] for l in lines), 1, "header only under the first group")
        uv = lines[lines.index("user-verification") + 1:lines.index("other")]
        self.assertEqual(uv[0].split(), ["8791", "kids-vpc-endpoint", "5d", "http://127.0.0.1:8791/",
                                         "~/github/claude-plans/user-verification/plan-pilot/kids-vpc-endpoint"])
        self.assertEqual(uv[1].split()[:3], ["8792", "b", "2h"])
        self.assertEqual(lines[-1].split()[:3], ["8803", "l2/l2-router", "1d"])
        self.assertEqual(len({l.index("http") for l in lines if "http" in l}), 1, "URL column aligned across groups")

    def test_cmd_ls_empty(self):
        self.assertEqual(self.out(cli.cmd_ls, None), "no live servers\n")


class Open(Base):
    def test_live_port_skips_start(self):
        self.register({"8791": {"pid": os.getpid(), "plan": "/x", "started": iso(timedelta())}})
        with mock.patch.object(cli, "cmd_start") as start:
            self.out(cli.cmd_open, cli.argparse.Namespace(target="8791", browser=None))
        start.assert_not_called()
        self.assertEqual(self.opened, [["open", "-a", "Google Chrome", "http://127.0.0.1:8791/"]])

    def test_dead_port_in_range_is_an_error(self):
        with self.assertRaises(SystemExit) as e:
            cli.cmd_open(cli.argparse.Namespace(target="8795", browser=None))
        self.assertEqual(e.exception.code, "plan-pilot: no live server on 8795")
        self.assertEqual(self.opened, [])

    def test_name_goes_through_serve_start(self):
        a = self.plan("feat/alpha")
        seen = []
        with mock.patch.object(cli, "cmd_start", lambda ns: (seen.append(ns.target), print(f"serving {ns.target}\nhttp://127.0.0.1:8799/"))):
            out = self.out(cli.cmd_open, cli.argparse.Namespace(target="alpha", browser="safari"))
        self.assertEqual(seen, [str(a)])
        self.assertIn("http://127.0.0.1:8799/", out)
        self.assertEqual(self.opened, [["open", "-a", "Safari", "http://127.0.0.1:8799/"]])

    def test_real_start_round_trip(self):
        a = self.plan("feat/alpha")
        shutil.copy(ROOT / "l3/l3-plan-render/tests/fixtures/simple/plan.md", a / "plan.md")
        self.addCleanup(lambda: [os.kill(r["pid"], signal.SIGTERM) for r in cli.live().values()])
        out = self.out(cli.cmd_open, cli.argparse.Namespace(target="feat/alpha", browser="firefox"))
        url = out.split()[-1]
        port = url.rstrip("/").rsplit(":", 1)[1]
        self.assertEqual(cli.live()[port]["plan"], str(a))
        self.assertEqual(self.opened, [["open", "-a", "Firefox", url]])
        self.assertIn(f"stopped {port} alpha", self.out(cli.cmd_kill, cli.argparse.Namespace(ids=[port], all=False, older_than=None)))
        self.assertEqual(cli.live(), {})

    def test_browser_names(self):
        self.assertEqual(cli.browser_app(), "Google Chrome")
        self.assertEqual([cli.browser_app(n) for n in ("safari", "firefox", "arc", "Edge")],
                         ["Safari", "Firefox", "Arc", "Microsoft Edge"])
        self.assertEqual(cli.browser_app("Brave Browser"), "Brave Browser")
        with mock.patch.dict(os.environ, {"PLAN_PILOT_BROWSER": "firefox"}):
            self.assertEqual(cli.browser_app(), "Firefox")
            self.assertEqual(cli.browser_app("arc"), "Arc")

    def test_ctrl_c_exits_130(self):
        with mock.patch.object(cli, "cmd_ls", side_effect=KeyboardInterrupt), self.assertRaises(SystemExit) as e:
            self.out(cli.main, ["ls"])
        self.assertEqual(e.exception.code, 130)


class Kill(Base):
    def rows(self, **procs):
        rows = {p: {"pid": proc.pid, "plan": str(self.root.resolve() / "f" / p), "started": iso(timedelta(days=int(p) - 8790))}
                for p, proc in procs.items()}
        self.register(rows)
        return rows

    def kill(self, ids=(), all=False, older_than=None, answer=None):
        ns = cli.argparse.Namespace(ids=list(ids), all=all, older_than=older_than)
        side = answer if callable(answer) else [answer] if answer is not None else EOFError
        with mock.patch("builtins.input", side_effect=side):
            return self.out(cli.cmd_kill, ns)

    def test_ids_stop_and_skip_non_serve(self):
        good, bare, editor = self.sleeper(), self.sleeper(["serve.py"]), self.sleeper(["vim", "serve.py"])
        self.rows(**{"8791": good, "8792": bare, "8793": editor})
        out = self.kill(["8792", "typeahead", "8793", "8791", "8800"])
        self.assertIn("skip 8792: not a plan server", out)
        self.assertIn("skip 8793: not a plan server", out)
        self.assertIn("stopped 8791 8791\n", out)
        self.assertIn("skip 8800: no live server with that id", out)
        self.assertIn("skip typeahead: ids are the ports in the ID column of `plan-pilot ls`", out)
        self.assertIsNotNone(good.wait(5))
        self.assertIsNone(bare.poll())
        self.assertIsNone(editor.poll())

    def test_all_asks_and_no_stops_nothing(self):
        a, b = self.sleeper(), self.sleeper()
        self.rows(**{"8791": a, "8792": b})
        out = self.kill(all=True, answer="n")
        self.assertIn("  8791", out)
        self.assertIn("  8792", out)
        self.assertIn("nothing stopped", out)
        self.assertIsNone(a.poll())
        self.assertIsNone(b.poll())

    def test_eof_at_prompt_stops_nothing(self):
        a = self.sleeper()
        self.rows(**{"8791": a})
        self.assertTrue(self.kill(all=True).endswith("\nnothing stopped\n"))
        self.assertIsNone(a.poll())

    def test_older_than_yes_stops_only_old(self):
        young, old = self.sleeper(), self.sleeper()
        self.rows(**{"8791": young, "8794": old})                 # 1d and 4d old
        out = self.kill(older_than=cli.duration("3d"), answer="y")
        self.assertIn("  8794", out)
        self.assertNotIn("8791", out)
        self.assertIsNotNone(old.wait(5))
        self.assertIsNone(young.poll())

    def test_registry_moved_while_prompting(self):
        a, b, c = self.sleeper(), self.sleeper(), self.sleeper()
        rows = self.rows(**{"8791": a, "8792": b})

        def answer(_):                              # 8792 now belongs to another server
            self.register({**rows, "8792": {**rows["8792"], "pid": c.pid}})
            return "y"
        out = self.kill(all=True, answer=answer)
        self.assertIn("stopped 8791", out)
        self.assertIn("skip 8792: no longer the server listed", out)
        self.assertIsNone(b.poll())
        self.assertIsNone(c.poll())

    def test_needs_ids_or_flag(self):
        with self.assertRaises(SystemExit):
            self.kill()
        with self.assertRaises(SystemExit):
            self.kill(["8791"], all=True)

    def test_alias(self):
        with mock.patch.object(cli, "cmd_kill") as k:
            cli.main(["kill-session", "8791"])
        self.assertEqual(k.call_args[0][0].ids, ["8791"])


class Browse(Base):
    def test_levels(self):
        a = self.plan("feat/alpha")
        b = self.plan("feat/plan-pilot/beta")
        (a / "notes.md").write_text("x")
        (a / "my notes#1.md").write_text("x")
        (a / "sub").mkdir()
        (a / "sub/plan.md").write_text("x")
        (self.root / "empty").mkdir()
        (self.root / ".git").mkdir()
        root = self.root.resolve()
        self.assertEqual([n for n, _ in cli.entries(root, [])], ["feat"])
        self.assertEqual(cli.entries(root, [root / "feat"]), [("alpha", a), ("plan-pilot/beta", b)])
        pages = cli.entries(root, [root / "feat", a])
        self.assertEqual([n for n, _ in pages], ["index", "my notes#1", "notes", "sub/index"])
        self.assertEqual([cli.page_url(p, a) for _, p in pages], ["", "my%20notes%231.html", "notes.html", "sub/"])

    def test_live_marker_follows_symlinks_and_filter(self):
        a = self.plan("feat/alpha")
        link = self.d / "link"
        link.symlink_to(a)
        reg = {"8791": {"pid": 1, "plan": str(a), "started": ""}}
        self.assertEqual(cli.serving(reg, link)[0], "8791")
        self.assertIsNone(cli.serving(reg, self.plan("feat/other")))
        rows = [("alpha", None), ("Beta", None), ("gamma", None)]
        self.assertEqual(cli.filtered(rows, "b"), [("Beta", None)])
        self.assertEqual(cli.filtered(rows, ""), rows)

    def test_picker_rows(self):
        self.assertEqual(cli.picker_rows("chrome"), (list(cli.BROWSERS), 0))
        self.assertEqual(cli.picker_rows("Safari")[1], 1)
        names, i = cli.picker_rows("Brave Browser")
        self.assertEqual((names[-1], i), ("Brave Browser", len(cli.BROWSERS)))


class Install(Base):
    dest = property(lambda self: self.home / ".local/bin/plan-pilot")

    def test_writes_launcher_and_path_hint(self):
        with mock.patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}):
            out = self.out(cli.cmd_install, None)
        self.assertEqual(self.dest.read_text(), cli.LAUNCHER)
        self.assertTrue(os.access(self.dest, os.X_OK))
        self.assertTrue(out.startswith("wrote "))
        self.assertIn('export PATH="$HOME/.local/bin:$PATH"', out)
        with mock.patch.dict(os.environ, {"PATH": f"{self.home}/.local/bin:/usr/bin"}):
            out = self.out(cli.cmd_install, None)
        self.assertTrue(out.startswith("replaced "))
        self.assertNotIn("export PATH", out)

    def test_replaces_symlink_not_its_target(self):
        target = self.d / "precious"
        target.write_text("keep me")
        self.dest.parent.mkdir(parents=True)
        self.dest.symlink_to(target)
        self.assertTrue(self.out(cli.cmd_install, None).startswith("replaced "))
        self.assertFalse(self.dest.is_symlink())
        self.assertEqual(self.dest.read_text(), cli.LAUNCHER)
        self.assertEqual(target.read_text(), "keep me")


if __name__ == "__main__":
    unittest.main()


class PythonVersion(unittest.TestCase):
    def test_old_python_gets_a_one_line_error(self):
        old = "/usr/bin/python3"
        probe = subprocess.run([old, "-c", "import sys; sys.exit(sys.version_info >= (3, 10))"]) if os.path.exists(old) else None
        if probe is None or probe.returncode:
            self.skipTest("no python older than 3.10 at /usr/bin/python3")
        r = subprocess.run([old, str(ROOT / "bin/plan-pilot"), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("needs Python 3.10+", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
