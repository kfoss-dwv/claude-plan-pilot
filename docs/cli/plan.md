---
title: plan-pilot CLI
contract: 2
type: l2-adapter-pre-determined-plan-write
eyebrow: claude-plan-pilot · bin/plan-pilot · 2026-12-04
h1: Manage and browse plan-pilot pages from a plain terminal, outside Claude.
summary: A stdlib-Python `plan-pilot` command shipped in the plugin's `bin/`, reached from your shell through a 2-line launcher in `~/.local/bin`. Subcommands `ls`, `kill`, `open` and `browse` sit on top of serve.py's existing server registry.
chips: new bin/plan-pilot | plugin + launcher | stdlib only | no serve.py change
tabs: plan
---
# Plan

## Context {#p-context}
serve.py already starts, lists and stops servers through a registry; there's no terminal command for it, and the plugin's own path changes on every update.

`serve.py start DIR` detaches a server on a port in 8790–8839 and records it in `~/.claude-plan-pilot/ports.json` (`{port: {pid, plan, started}}`). Dead pids are pruned on every read. `list` and `stop` exist, but only via the full script path inside the plugin cache.

```py l3/l3-plan-render/scripts/serve.py:388 before
def cmd_list(a):
    with registry() as box:
        reg = box["reg"]
    if not reg:
        print("no live servers")
    for p, r in sorted(reg.items()):
        print(f"http://127.0.0.1:{p}/  pid {r['pid']}  {r['plan']}  since {r['started']}")
```

- Installed copy lives at `~/.claude/plugins/cache/claude-plan-pilot/claude-plan-pilot/<version>/`; the version folder changes on update, so nothing outside can point at it directly.
- A plugin `bin/` is on PATH only inside Claude Code's Bash tool, not your shell.
- `~/.local/bin` is not on your zsh PATH today.
- Servers never stop on their own (19 were live on 2026-12-04, oldest from Nov 29).
- `plans_root` is stored in `~/.claude/settings.json` → `pluginConfigs."claude-plan-pilot@claude-plan-pilot".options.plans_root`; plans are `<plans_root>/<feature>/<plan>/plan.md` (older ones `<feature>/plan-pilot/<plan>`).

## Flow {#p-flow .open}
The launcher runs the current install's `bin/plan-pilot`, which dispatches: `ls`/`kill` read the registry; `open` and browse's `o` go through `serve.py start` to `open -a`. One-time `install` is fold 01.

```flow
{
  "id": "cli-flow",
  "caption": "Every box is new; serve.py and ports.json are reused unchanged",
  "layout": { "hgap": 28 },
  "nodes": [
    { "id": "run", "shape": "start", "name": "plan-pilot <cmd>", "sub": "typed in your terminal", "state": "new" },
    { "id": "launcher", "shape": "action", "name": "~/.local/bin/plan-pilot", "sub": "finds current installPath", "state": "new" },
    { "id": "dispatch", "shape": "decision", "name": "Subcommand?", "state": "new" },
    { "id": "resolve", "shape": "decision", "name": "Live port?", "state": "new" },
    { "id": "name_path", "shape": "action", "name": "name → plan dir", "sub": "under plans_root", "state": "new" },
    { "id": "start", "shape": "call", "name": "serve.py start DIR", "sub": "reuses a live server", "state": "new" },
    { "id": "browser", "shape": "call", "name": "open -a <browser> URL", "sub": "chrome unless --browser", "state": "new" },
    { "id": "opened", "shape": "stop", "name": "page open, prompt back", "outcome": "ok", "state": "new" },
    { "id": "ls", "shape": "action", "name": "ls", "sub": "registry → group by feature", "state": "new" },
    { "id": "ls_out", "shape": "stop", "name": "table printed", "outcome": "ok", "state": "new" },
    { "id": "tui", "shape": "action", "name": "browse", "sub": "curses file browser", "state": "new" },
    { "id": "picker", "shape": "action", "name": "o: browser picker", "sub": "chrome preselected", "state": "new" },
    { "id": "kill_args", "shape": "action", "name": "kill <ids>", "sub": "--all / --older-than: y/n", "state": "new" },
    { "id": "kill_check", "shape": "action", "name": "check pid is serve.py", "sub": "else skip that id", "state": "new" },
    { "id": "sigterm", "shape": "action", "name": "SIGTERM pid", "sub": "wait ≤2s for release", "state": "new" },
    { "id": "killed", "shape": "stop", "name": "stopped <id> <name>", "outcome": "ok", "state": "new" }

  ],
  "edges": [
    { "from": "run", "to": "launcher" },
    { "from": "launcher", "to": "dispatch" },
    { "from": "dispatch", "to": "resolve", "label": "open" },
    { "from": "resolve", "to": "browser", "label": "yes" },
    { "from": "resolve", "to": "name_path", "label": "no" },
    { "from": "name_path", "to": "start" },
    { "from": "start", "to": "browser" },
    { "from": "browser", "to": "opened" },
    { "from": "dispatch", "to": "ls", "label": "ls" },
    { "from": "ls", "to": "ls_out" },
    { "from": "kill_check", "to": "sigterm" },
    { "from": "sigterm", "to": "killed" },
    { "from": "dispatch", "to": "tui", "label": "browse" },
    { "from": "dispatch", "to": "kill_args", "label": "kill" },
    { "from": "kill_args", "to": "kill_check" },
    { "from": "tui", "to": "kill_check", "label": "k" },
    { "from": "tui", "to": "picker", "label": "o" },
    { "from": "picker", "to": "start", "label": "Enter" }

  ]
}
```

### launcher
The only file outside the plugin. `plan-pilot install` writes it once; it never points at a version folder, so plugin updates need nothing. It reads the install path Claude Code records for the plugin and `exec`s that copy's `bin/plan-pilot` with every argument passed through.

```sh ~/.local/bin/plan-pilot
#!/bin/sh
root=$(python3 -c 'import json,os; d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json"))); print(d["plugins"]["claude-plan-pilot@claude-plan-pilot"][0]["installPath"])')
# root = ~/.claude/plugins/cache/claude-plan-pilot/claude-plan-pilot/0.5.0
exec "$root/bin/plan-pilot" "$@"
```

### dispatch
argparse subparsers, the same pattern serve.py uses: `ls`, `kill` (alias `kill-session`), `open`, `browse`, `install`. The CLI imports serve.py's `registry()`, `pid_alive` and `cmd_start` from `../l3/l3-plan-render/scripts/` instead of copying them.

### resolve
`open` takes a port, a `feature/plan`, a bare plan name, or a path. A number that is a live port in the registry skips straight to the browser with `http://127.0.0.1:<port>/`.

### name_path
Turns a name into the same absolute dir serve.py registered, so serve.py's own registry check finds a running server. `feature/plan` → `<plans_root>/feature/plan`; a bare name searches `plans_root` for a dir of that name holding `plan.md` (also finds `<feature>/plan-pilot/<plan>`); several matches → list them and exit 1; a path is resolved as given.

```pseudo-py bin/plan-pilot
def plan_dir(arg):
    if Path(arg).expanduser().exists(): return Path(arg).expanduser().resolve()
    root = plans_root()                       # settings.json pluginConfigs, default ~/github/claude-plans
    if "/" in arg: return (root / arg).resolve()
    hits = [p.parent for p in root.rglob("plan.md") if p.parent.name == arg]
    if len(hits) != 1: die(f"{len(hits)} plans named {arg}: " + ", ".join(map(str, hits)))
    return hits[0]
```

### start
`serve.py start DIR` returns at once with the URL: if the registry already has DIR it prints the live port, otherwise it forks a detached server (`start_new_session=True`) and waits for it to be ready. That's why the terminal and the browse screen never block.

### ls
Reads the registry, works out each row's feature as the first folder under `plans_root` (outside it → `other`, labelled by its last two folders), and prints groups sorted by feature, rows by port. Columns: `ID` (port), `NAME` (plan folder), `AGE` (`5d`, `2h`, `25m` from `started`), `URL`, `PATH` (`~`-shortened).

```text
user-verification
  ID    NAME               AGE  URL                     PATH
  8791  kids-vpc-endpoint  5d   http://127.0.0.1:8791/  ~/github/claude-plans/user-verification/plan-pilot/kids-vpc-endpoint
other
  8803  docs/l2-router     1d   http://127.0.0.1:8803/  ~/github/claude-plan-pilot/docs/levels/l2/l2-router
```

### kill_check
The registry only knows a pid is alive; after a crash macOS can hand that pid to another program. Before signalling, `ps -p PID -o command=` must contain `serve.py`; if not, that id prints `skip <id>: not a plan server` and the rest go on. `kill 8791 8792` stops each id at once; `--all` and `--older-than 3d` print the list they'd stop and ask `y/n` first.

### tui
`curses.wrapper` loop: read a key, change the cwd or cursor, redraw. Levels are features → plans → the plan's pages (each `.md` listed by its page name, `plan.md` → `index`), so a never-opened plan still shows. Keys: `↑↓` move, `→` in, `←` out, `o` browser picker, `k` kill the selected plan's server (same pid check and SIGTERM as `kill`; only on a ● row, the marker clears on redraw), `/` filter, `q` quit. A `● 8791` marker shows plans that are live in the registry.

### picker
A small list (chrome, safari, firefox, arc, edge) with chrome selected; `↑↓` then `Enter`, `Esc` cancels. The CLI's `--browser` takes the same short names (any other value goes to `open -a` as is); `PLAN_PILOT_BROWSER` changes the default.

## 01 install {#p-01}
One-time: writes the launcher (see the launcher node note) and checks PATH.

Writes the launcher above to `~/.local/bin/plan-pilot` and marks it executable. It never edits `~/.zshrc`: if `~/.local/bin` isn't on `$PATH` it prints `export PATH="$HOME/.local/bin:$PATH"` to add. Run once from a Claude session (where the plugin's `bin/` is already on PATH) or by its full cache path.
