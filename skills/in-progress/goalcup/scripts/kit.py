#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Compact agent-kit for a /goal Cup run: build it, install it into goalcup's Claude Code home, check the run.

  kit.py build --out DIR [--allow-dirty] [--force]   # cost + persist + goalcup-run, frozen with MANIFEST.txt
  kit.py install --kit DIR [--config-dir DIR] [--dry-run]
  kit.py preflight [FOLDER] [--practice]             # the project folder rules goalcup start checks, and more
  kit.py prompt FILE                                 # length, starred text, slash lines, secrets, required asks
  kit.py --selftest

The kit holds only what the run needs: agent-kit's cost and persist sub-skills (no Paperclip board),
a slim agent-kit router without the yes / no offer, and the goalcup-run rules. Install copies the skills
into the home's skills/ folder and merges three hooks into its settings.json; it never touches your own
~/.claude. The default home is the one goalcup setup creates for claude-code-cli.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO = SKILL_DIR.parents[1].parent
AGENT_KIT = REPO / "skills" / "shipped" / "agent-kit"
MARKER = ".goalcup-kit"
MANIFEST = "MANIFEST.txt"
PROMPT_LIMIT = 4000
PROMPT_MARGIN = 3600
ALLOWED = (".gitignore", ".DS_Store", ".env", ".env.*")
TOKEN_LINE = re.compile(r"GH_TOKEN=github_pat_[A-Za-z0-9_]+")
SECRET = re.compile(r"github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}")
SYNCED = ("Desktop", "Documents", "Dropbox", "OneDrive", "iCloud", "Google Drive", "Mobile Documents")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".venv")


def default_config_dir():
    if os.environ.get("GOALCUP_HOME"):
        return Path(os.environ["GOALCUP_HOME"]) / "homes" / "claude-code-cli"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "goalcup" / "homes" / "claude-code-cli"
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "goalcup" / "homes" / "claude-code-cli"


def git(*args, cwd=REPO):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(out, allow_dirty=False, force=False, agent_kit=AGENT_KIT, skill_dir=SKILL_DIR):
    out = Path(out)
    sources = [agent_kit / "cost", agent_kit / "persist", skill_dir / "kit"]
    dirty = git("status", "--porcelain", "--", *map(str, sources))
    if dirty and not allow_dirty:
        raise SystemExit("uncommitted changes in the kit's sources; commit them so the disclosed copy matches "
                         "a commit, or pass --allow-dirty for a practice kit:\n" + dirty)
    if out.exists() and any(out.iterdir()):
        if not (force and (out / MANIFEST).exists()):
            raise SystemExit(f"{out} is not empty; pass --force to replace a kit built here before")
        shutil.rmtree(out)
    skills = out / "skills"
    shutil.copytree(skill_dir / "kit" / "goalcup-run", skills / "goalcup-run", ignore=IGNORE)
    (skills / "agent-kit").mkdir(parents=True)
    shutil.copy2(skill_dir / "kit" / "agent-kit" / "SKILL.md", skills / "agent-kit" / "SKILL.md")
    shutil.copytree(agent_kit / "cost", skills / "agent-kit" / "cost", ignore=IGNORE)
    shutil.copytree(agent_kit / "persist", skills / "agent-kit" / "persist",
                    ignore=shutil.ignore_patterns("board", "__pycache__", "*.pyc", ".venv"))
    commit = git("rev-parse", "HEAD") or "unknown"
    files = sorted(p for p in skills.rglob("*") if p.is_file())
    lines = [f"source: https://github.com/th3r-dev/th3-skills/tree/{commit}",
             f"commit: {commit}", f"dirty: {'yes' if dirty else 'no'}",
             f"built: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}", ""]
    lines += [f"{sha256(p)}  {p.relative_to(out).as_posix()}" for p in files]
    (out / MANIFEST).write_text("\n".join(lines) + "\n")
    return out, len(files), commit, bool(dirty)


def hook_entries(config_dir):
    skills = Path(config_dir) / "skills" / "agent-kit"
    persist = f'uv run --script "{skills / "persist" / "scripts" / "persist.py"}" hook'
    guard = f'uv run --script "{skills / "cost" / "scripts" / "agent_guard.py"}"'
    return [("Stop", None, persist), ("PreToolUse", "AskUserQuestion", persist), ("PreToolUse", "Agent", guard)]


def merge_hooks(settings, entries):
    hooks = settings.setdefault("hooks", {})
    added = 0
    for event, matcher, command in entries:
        groups = hooks.setdefault(event, [])
        present = any(h.get("command") == command for g in groups for h in g.get("hooks", []))
        if present:
            continue
        group = {"hooks": [{"type": "command", "command": command}]}
        if matcher:
            group = {"matcher": matcher, **group}
        groups.append(group)
        added += 1
    return added


def audit_home(config_dir, ours):
    """Warnings about what else this home loads: it all becomes disclosed context."""
    config_dir = Path(config_dir)
    warnings = []
    skills = config_dir / "skills"
    extra = sorted(p.name for p in skills.iterdir() if p.is_dir() and p.name not in ours) if skills.is_dir() else []
    if extra:
        warnings.append(f"other skills in this home load too and are disclosed with the run: {', '.join(extra)}")
    settings = read_json(config_dir / "settings.json")
    plugins = sorted(k for k, v in (settings.get("enabledPlugins") or {}).items() if v)
    if plugins:
        warnings.append(f"enabled plugins load their skills and hooks into the run: {', '.join(plugins)}")
    servers = sorted(set(settings.get("mcpServers") or {}) | set(read_json(config_dir / ".claude.json").get("mcpServers") or {}))
    if servers:
        warnings.append(f"MCP servers start with the run and are disclosed: {', '.join(servers)}")
    if (settings.get("permissions") or {}).get("defaultMode") != "bypassPermissions":
        warnings.append("permissions.defaultMode is not bypassPermissions: run `goalcup setup` and answer yes, "
                        "or the agent stops at the first permission prompt")
    warnings.append("claude.ai connectors and synced plugins of the signed-in account also arrive at launch; "
                    "turn off the ones the run must not reach (Gmail, Drive, Jira...) in claude.ai settings")
    return warnings


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}


def install(kit, config_dir, dry_run=False):
    kit, config_dir = Path(kit), Path(config_dir)
    if not (kit / MANIFEST).exists():
        raise SystemExit(f"{kit} has no {MANIFEST}; build it first with `kit.py build --out {kit}`")
    if not config_dir.is_dir():
        raise SystemExit(f"{config_dir} does not exist; run `goalcup setup --harness claude-code-cli` first")
    names = sorted(p.name for p in (kit / "skills").iterdir() if p.is_dir())
    for name in names:
        dest = config_dir / "skills" / name
        if dest.exists() and not (dest / MARKER).exists():
            raise SystemExit(f"{dest} exists and was not installed by this kit; move it away first")
    settings_path = config_dir / "settings.json"
    settings = read_json(settings_path)
    added = merge_hooks(settings, hook_entries(config_dir))
    actions = [f"copy skills/{n} -> {config_dir / 'skills' / n}" for n in names]
    actions.append(f"merge {added} hook(s) into {settings_path}" if added else f"hooks already in {settings_path}")
    if not dry_run:
        for name in names:
            dest = config_dir / "skills" / name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(kit / "skills" / name, dest, ignore=IGNORE)
            shutil.copy2(kit / MANIFEST, dest / MARKER)
        if added:
            if settings_path.exists():
                shutil.copy2(settings_path, settings_path.with_name(f"settings.json.bak-{int(time.time())}"))
            settings_path.write_text(json.dumps(settings, indent=2) + "\n")
    return actions, audit_home(config_dir, names)


def inside_git(folder):
    return any((p / ".git").exists() for p in [folder, *folder.parents])


def covered(name, patterns):
    hit = False
    for raw in patterns:
        negate = raw.startswith("!")
        pattern = raw[1:] if negate else raw
        if fnmatch.fnmatch(name, pattern.strip("/")):
            hit = not negate
    return hit


def preflight(folder, practice=False):
    folder = Path(folder).resolve()
    errors, warnings = [], []
    if not folder.is_dir():
        return [f"{folder} is not a folder"], warnings
    if inside_git(folder):
        errors.append("the folder is inside a Git repository; use a folder outside any repository")
    entries = sorted(p.name for p in folder.iterdir())
    for name in entries:
        if name == ".envrc" or not any(fnmatch.fnmatch(name, a) for a in ALLOWED):
            errors.append(f"{name}: only .gitignore, .DS_Store and .env / .env.* files may be in the folder")
    envs = [n for n in entries if n == ".env" or (n.startswith(".env.") and n != ".envrc")]
    gitignore = folder / ".gitignore"
    patterns = [ln.strip() for ln in gitignore.read_text().splitlines()
                if ln.strip() and not ln.startswith("#")] if gitignore.exists() else []
    for name in envs:
        if not covered(name, patterns):
            errors.append(f"{name} is not covered by .gitignore (a `.env*` line covers every one)")
    env_local = folder / ".env.local"
    if not practice:
        if not env_local.exists():
            errors.append(".env.local is missing; a competition run needs its GH_TOKEN line")
        else:
            raw = env_local.read_bytes()
            lines = raw.decode(errors="replace").split("\n")
            tokens = [ln for ln in lines if ln.startswith("GH_TOKEN")]
            if b"\r" in raw:
                errors.append(".env.local has a carriage return; goalcup refuses it")
            if len(tokens) != 1 or not TOKEN_LINE.fullmatch(tokens[0]):
                errors.append(".env.local needs exactly one line `GH_TOKEN=github_pat_...`: no export, quotes or spaces")
    if env_local.exists() and env_local.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        warnings.append(".env.local is readable by other users; `chmod 600 .env.local`")
    if any(part in SYNCED for part in folder.parts) or str(folder).startswith("/mnt/"):
        warnings.append("the folder is in a synced folder or on a Windows drive; the service may upload .env.local")
    for tool, why in (("uv", "the kit's hooks run through uv"), ("goalcup", "the run needs it"), ("git", "the agent pushes with it")):
        if not shutil.which(tool):
            warnings.append(f"`{tool}` is not on PATH: {why}")
    return errors, warnings


def check_prompt(text):
    errors, warnings = [], []
    size = len(text)
    if size > PROMPT_LIMIT:
        errors.append(f"{size} characters, over the {PROMPT_LIMIT} the rules ask for (not refused, but reviewed)")
    elif size > PROMPT_MARGIN:
        warnings.append(f"{size} characters, close to the {PROMPT_LIMIT} limit")
    if SECRET.search(text):
        errors.append("a token or key is in the prompt, and every prompt is published; keep keys in .env.local")
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("/"):
            errors.append(f"line {number} starts with `/`: a harness command counts as typing (never `/goal`)")
        if "*" in line:
            warnings.append(f"line {number} has `*`: starred text is reviewed as possible hidden context")
    low = text.lower()
    for need, why in (("mit", "the MIT License"), ("goalcup.md", "a GOALCUP.md at the root"), ("push", "pushing to main often")):
        if need not in low:
            warnings.append(f"the prompt does not ask for {why}")
    if "<" in text and ">" in text and re.search(r"<[^<>\n]{2,80}>", text):
        warnings.append("a `<...>` placeholder is still in the prompt")
    return size, errors, warnings


def show(errors, warnings, ok):
    for e in errors:
        print(f"FAIL {e}")
    for w in warnings:
        print(f"warn {w}")
    print(ok if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        fake_kit = tmp / "agent-kit"
        for sub in ("cost/scripts", "persist/scripts", "persist/board"):
            (fake_kit / sub).mkdir(parents=True)
        (fake_kit / "cost" / "SKILL.md").write_text("cost")
        (fake_kit / "persist" / "SKILL.md").write_text("persist")
        (fake_kit / "persist" / "board" / "compose.yaml").write_text("board")
        out, count, _, _ = build(tmp / "kit", allow_dirty=True, agent_kit=fake_kit)
        assert (out / "skills" / "goalcup-run" / "SKILL.md").exists()
        assert (out / "skills" / "agent-kit" / "SKILL.md").exists()
        assert not (out / "skills" / "agent-kit" / "persist" / "board").exists()
        manifest = (out / MANIFEST).read_text()
        assert manifest.count("  skills/") == count and "commit:" in manifest
        try:
            build(out, allow_dirty=True, agent_kit=fake_kit)
            raise AssertionError("build over a kit without --force")
        except SystemExit:
            pass
        build(out, allow_dirty=True, force=True, agent_kit=fake_kit)

        home = tmp / "home"
        (home / "skills" / "other").mkdir(parents=True)
        (home / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"},
                                                        "skipDangerousModePermissionPrompt": True}))
        actions, warnings = install(out, home, dry_run=True)
        assert not (home / "skills" / "goalcup-run").exists() and "merge 3 hook(s)" in actions[-1]
        install(out, home)
        settings = read_json(home / "settings.json")
        assert settings["permissions"]["defaultMode"] == "bypassPermissions"
        assert len(settings["hooks"]["PreToolUse"]) == 2 and len(settings["hooks"]["Stop"]) == 1
        assert (home / "skills" / "agent-kit" / MARKER).exists()
        actions, warnings = install(out, home)
        assert "already" in actions[-1] and len(read_json(home / "settings.json")["hooks"]["PreToolUse"]) == 2
        assert any("other" in w for w in warnings) and not any("defaultMode" in w for w in warnings)
        (home / "skills" / "goalcup-run" / MARKER).unlink()
        try:
            install(out, home)
            raise AssertionError("install over a foreign skill")
        except SystemExit:
            pass

        run = tmp / "run"
        run.mkdir()
        (run / ".gitignore").write_text(".env*\n")
        (run / ".env.local").write_text("GH_TOKEN=github_pat_" + "a" * 30 + "\n")
        os.chmod(run / ".env.local", 0o600)
        errors, _ = preflight(run)
        assert errors == [], errors
        (run / "README.md").write_text("x")
        (run / ".envrc").write_text("x")
        (run / ".env.keys").write_text("x")
        (run / ".gitignore").write_text(".env.local\n")
        errors, _ = preflight(run)
        text = " ".join(errors)
        assert "README.md" in text and ".envrc" in text and ".env.keys is not covered" in text
        for name in ("README.md", ".envrc", ".env.keys"):
            (run / name).unlink()
        (run / ".gitignore").write_text(".env*\n!.env.local\n")
        assert any(".env.local is not covered" in e for e in preflight(run)[0])
        (run / ".gitignore").write_text(".env*\n")
        (run / ".env.local").write_text("export GH_TOKEN='github_pat_abc'\r\n")
        assert sum("GH_TOKEN" in e or "carriage" in e for e in preflight(run)[0]) == 2
        assert preflight(run, practice=True)[0] == []
        (run / ".git").mkdir()
        assert any("inside a Git" in e for e in preflight(run, practice=True)[0])

        good = "Build a thing. Ship it under the MIT License, keep GOALCUP.md current, push to main often.\n"
        assert check_prompt(good)[1:] == ([], [])
        _, errors, warnings = check_prompt("x" * 4001 + "\n/goal finish\n**bold** github_pat_" + "b" * 30)
        assert len(errors) == 3 and any("`*`" in w for w in warnings) and any("MIT" in w for w in warnings)
        assert any("placeholder" in w for w in check_prompt(good + "Goal: <one-sentence product>")[2])
    print("selftest ok")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--selftest", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--allow-dirty", action="store_true")
    b.add_argument("--force", action="store_true")
    i = sub.add_parser("install")
    i.add_argument("--kit", required=True)
    i.add_argument("--config-dir", default=None)
    i.add_argument("--dry-run", action="store_true")
    f = sub.add_parser("preflight")
    f.add_argument("folder", nargs="?", default=".")
    f.add_argument("--practice", action="store_true")
    sub.add_parser("prompt").add_argument("file")
    args = p.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.cmd == "build":
        out, count, commit, dirty = build(args.out, args.allow_dirty, args.force)
        print(f"built {out}: {count} files from th3-skills {commit[:12]}{' (dirty: practice only)' if dirty else ''}")
        print(f"disclose with the run: {out / MANIFEST}")
        return 0
    if args.cmd == "install":
        config_dir = Path(args.config_dir) if args.config_dir else default_config_dir()
        actions, warnings = install(args.kit, config_dir, args.dry_run)
        for a in actions:
            print(("would " if args.dry_run else "") + a)
        return show([], warnings, "installed" if not args.dry_run else "dry run, nothing changed")
    if args.cmd == "preflight":
        errors, warnings = preflight(args.folder, args.practice)
        return show(errors, warnings, "folder ok")
    if args.cmd == "prompt":
        size, errors, warnings = check_prompt(Path(args.file).read_text())
        print(f"{size} characters")
        return show(errors, warnings, "prompt ok")
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
