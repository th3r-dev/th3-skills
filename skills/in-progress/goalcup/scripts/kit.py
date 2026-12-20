#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Compact agent-kit for a /goal Cup run: build it, install it into goalcup's Claude Code home, check the run.

  kit.py build --out DIR [--with SKILL ...] [--no-comments-hook] [--allow-dirty] [--force]
                                                     # cost + persist + goalcup-run (+ shipped skills), frozen
  kit.py install --kit DIR [--config-dir DIR] [--dry-run]
  kit.py preflight [FOLDER] [--practice]             # the project folder rules goalcup start checks, and more
  kit.py prompt FILE                                 # length, starred text, slash lines, secrets, required asks
  kit.py --selftest

The kit holds only what the run needs: agent-kit's cost and persist sub-skills (no Paperclip board),
a slim agent-kit router without the yes / no offer, and the goalcup-run rules. `--with` adds whole shipped
th3-skills skills by name (design only with its page-building core); `--no-comments-hook` adds the no-comments hook, which needs software-engineer.
Install copies the skills into the home's skills/ folder, merges the kit's hooks into its settings.json and
removes what an earlier kit left there; it never touches your own ~/.claude. The default home is the one goalcup setup creates for claude-code-cli.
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
SHIPPED = REPO / "skills" / "shipped"
AGENT_KIT = SHIPPED / "agent-kit"
NOT_EXTRA = {"agent-kit": "its cost and persist parts are in the kit already, without the yes / no offer",
             "security-team": "it runs ARTEX, a second agent with its own model, and only a person may call it"}
PAGE_ONLY = ("flow", "banner-design", "thumbnail-keyart", "cutaway", "examples", "assets")
SLIM = {"design": PAGE_ONLY}
NO_CREDIT = {"commit": "", "pr": ""}
NO_COMMENTS = Path("software-engineer") / "scripts" / "no_comments.py"
MARKER = ".goalcup-kit"
MANIFEST = "MANIFEST.txt"
PROMPT_LIMIT = 4000
PROMPT_MARGIN = 3600
ALLOWED = (".gitignore", ".DS_Store", ".env", ".env.*")
TOKEN_LINE = re.compile(r"GH_TOKEN=github_pat_[A-Za-z0-9_]+")
SECRET = re.compile(r"github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}")
BOARD_SECTION = re.compile(r"### The board\n.*?(?=^## )", re.S | re.M)
NO_BOARD = ((" Progress shows on a Paperclip board in a container, with a summary", " Progress shows in a summary"),
            ("Summaries go to three places:", "Summaries go to two places:"),
            ("for `tail -f`;\n- the board, as comments on the run's own issue, with one sub-issue per task.\n", "for `tail -f`.\n"))
LINK = re.compile(r"\[([^\]]+)\]\((?!https?:)([^)#\s]*)(?:#([^)\s]*))?\)")
SYNCED = ("Desktop", "Documents", "Dropbox", "OneDrive", "iCloud", "Google Drive", "Mobile Documents")
JUNK = ("__pycache__", "*.pyc", ".venv")
IGNORE = shutil.ignore_patterns(*JUNK)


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


def without_board(text):
    """persist's guide without its Paperclip parts. A part that moved stops the build instead of staying in."""
    text, found = BOARD_SECTION.subn("", text)
    if not found or any(old not in text for old, _ in NO_BOARD):
        raise SystemExit("persist/SKILL.md changed: update BOARD_SECTION and NO_BOARD in kit.py")
    for old, new in NO_BOARD:
        text = text.replace(old, new)
    return text


def anchors(path):
    heads = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}


def unlink_missing(path):
    """Turn links to what the kit leaves out into plain text."""
    def keep(match):
        target = path.parent / match[2] if match[2] else path
        ok = target.exists() and (not match[3] or match[3] in anchors(target))
        return match[0] if ok else match[1]
    path.write_text(LINK.sub(keep, path.read_text(encoding="utf-8")), encoding="utf-8")


def check_kit(kit):
    """Problems between the kit's files and its manifest."""
    lines = (kit / MANIFEST).read_text(encoding="utf-8").splitlines()  # NOSONAR
    listed = {name: digest for digest, name in (ln.split("  ", 1) for ln in lines if "  skills/" in ln)}
    found = {p.relative_to(kit).as_posix(): p for p in (kit / "skills").rglob("*") if p.is_file()}
    changed = [n for n in listed if n in found and sha256(found[n]) != listed[n]]
    problems = ([f"changed: {n}" for n in changed] + [f"missing: {n}" for n in listed if n not in found]
                + [f"not in the manifest: {n}" for n in found if n not in listed])
    return problems, "dirty: yes" in lines, "hooks: kit, no-comments" in lines


def extra_skills(names, shipped=SHIPPED, no_comments=False):
    """The shipped skills to add, checked: each must exist, be callable by the agent and not clash with the kit."""
    names = list(dict.fromkeys(names))
    for name in names:
        if name in NOT_EXTRA:
            raise SystemExit(f"--with {name}: not added, {NOT_EXTRA[name]}")
        if Path(name).name != name:
            raise SystemExit(f"--with {name}: give a shipped skill's name, not a path")
        page = shipped / name / "SKILL.md"
        if not page.is_file():
            raise SystemExit(f"--with {name}: no {page}")
        if re.search(r"^disable-model-invocation:\s*true", page.read_text(encoding="utf-8"), re.M):
            raise SystemExit(f"--with {name}: only a person may call it, and nobody types during a run")
    if no_comments and "software-engineer" not in names:
        raise SystemExit("--no-comments-hook needs --with software-engineer, which holds the hook's script")
    return names


def build(out, allow_dirty=False, force=False, agent_kit=AGENT_KIT, skill_dir=SKILL_DIR, extras=(),
          shipped=SHIPPED, no_comments=False):
    out = Path(out)
    extras = extra_skills(extras, shipped, no_comments)
    sources = [agent_kit / "cost", agent_kit / "persist", skill_dir / "kit", *(shipped / n for n in extras)]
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
    for name in extras:
        shutil.copytree(shipped / name, skills / name, ignore=shutil.ignore_patterns(*JUNK, *SLIM.get(name, ())))
    guide = skills / "agent-kit" / "persist" / "SKILL.md"
    guide.write_text(without_board(guide.read_text(encoding="utf-8")), encoding="utf-8")
    for page in skills.rglob("*.md"):
        unlink_missing(page)
    commit = git("rev-parse", "HEAD") or "unknown"
    files = sorted(p for p in skills.rglob("*") if p.is_file())
    lines = [f"source: https://github.com/th3r-dev/th3-skills/tree/{commit}",
             f"commit: {commit}", f"dirty: {'yes' if dirty else 'no'}",
             f"built: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
             f"with: {', '.join(extras) or 'none'}", f"hooks: {'kit, no-comments' if no_comments else 'kit'}", ""]
    lines += [f"{sha256(p)}  {p.relative_to(out).as_posix()}" for p in files]
    (out / MANIFEST).write_text("\n".join(lines) + "\n")  # NOSONAR
    return out, len(files), commit, bool(dirty)


def hook_entries(config_dir, no_comments=False):
    skills = Path(config_dir) / "skills" / "agent-kit"
    persist = f'uv run --script "{skills / "persist" / "scripts" / "persist.py"}" hook'
    guard = f'uv run --script "{skills / "cost" / "scripts" / "agent_guard.py"}"'
    entries = [("Stop", None, persist), ("PreToolUse", "AskUserQuestion", persist), ("PreToolUse", "Agent", guard)]
    if no_comments:
        script = Path(config_dir) / "skills" / NO_COMMENTS
        entries.append(("PostToolUse", "Write|Edit|MultiEdit", f'uv run --no-project python "{script}" --hook'))
    return entries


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


def drop_hooks(settings, commands):
    """Remove hooks an earlier kit added and this one does not have."""
    dropped = 0
    for event, groups in list((settings.get("hooks") or {}).items()):
        for group in groups:
            kept = [h for h in group.get("hooks", []) if h.get("command") not in commands]
            dropped += len(group.get("hooks", [])) - len(kept)
            group["hooks"] = kept
        settings["hooks"][event] = [g for g in groups if g["hooks"]]
        if not settings["hooks"][event]:
            del settings["hooks"][event]
    return dropped


def left_over(config_dir, names):
    """Skills an earlier kit installed in this home that are not in this kit."""
    skills = config_dir / "skills"
    return sorted(p for p in skills.iterdir() if (p / MARKER).exists() and p.name not in names) if skills.is_dir() else []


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
    shared = Path.home() / ".agents" / "skills"
    if shared.is_dir():
        warnings.append(f"{shared} is readable by the agent but not in the kit; goalcup-run tells it to stay out")
    warnings.append("claude.ai connectors and synced plugins of the signed-in account also arrive at launch; "
                    "turn off the ones the run must not reach (Gmail, Drive, Jira...) in claude.ai settings")
    return warnings


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}


def read_settings(path):
    """The settings to merge into. Unreadable ones stop the install: writing would drop what they hold."""
    if not path.exists():
        return {}
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise SystemExit(f"{path} is not valid JSON ({e}); fix it first, nothing was changed")
    if not isinstance(settings, dict):
        raise SystemExit(f"{path} does not hold a JSON object; fix it first, nothing was changed")
    return settings


def install(kit, config_dir, dry_run=False):
    kit, config_dir = Path(kit), Path(config_dir)
    if not (kit / MANIFEST).exists():
        raise SystemExit(f"{kit} has no {MANIFEST}; build it first with `kit.py build --out {kit}`")
    if not config_dir.is_dir():
        raise SystemExit(f"{config_dir} does not exist; run `goalcup setup --harness claude-code-cli` first")
    problems, dirty, no_comments = check_kit(kit)
    if problems:
        raise SystemExit("the kit no longer matches its manifest; build it again:\n" + "\n".join(problems))
    names = sorted(p.name for p in (kit / "skills").iterdir() if p.is_dir())
    for name in names:
        dest = config_dir / "skills" / name
        if dest.exists() and not (dest / MARKER).exists():
            raise SystemExit(f"{dest} exists and was not installed by this kit; move it away first")
    settings_path = config_dir / "settings.json"
    settings = read_settings(settings_path)
    wanted = hook_entries(config_dir, no_comments)
    dropped = drop_hooks(settings, {e[2] for e in hook_entries(config_dir, True)} - {e[2] for e in wanted})
    added = merge_hooks(settings, wanted)
    credit_off = "attribution" not in settings
    settings.setdefault("attribution", dict(NO_CREDIT))
    old = left_over(config_dir, names)
    actions = [f"copy skills/{n} -> {config_dir / 'skills' / n}" for n in names]
    actions += [f"remove {p}, from an earlier kit" for p in old]
    if dropped:
        actions.append(f"remove {dropped} hook(s) of an earlier kit from {settings_path}")
    if credit_off:
        actions.append(f"turn off the AI credit line in commits in {settings_path}")
    actions.append(f"merge {added} hook(s) into {settings_path}" if added else f"hooks already in {settings_path}")
    if not dry_run:
        for path in old:
            shutil.rmtree(path)
        for name in names:
            dest = config_dir / "skills" / name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(kit / "skills" / name, dest, ignore=IGNORE)
            shutil.copy2(kit / MANIFEST, dest / MARKER)
        if added or dropped or credit_off:
            if settings_path.exists():
                shutil.copy2(settings_path, settings_path.with_name(f"settings.json.bak-{int(time.time())}"))
            settings_path.write_text(json.dumps(settings, indent=2) + "\n")
    warnings = audit_home(config_dir, names)
    if dirty:
        warnings.insert(0, "this kit was built from uncommitted files: practice only, its commit does not show what ran")
    return actions, warnings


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
    for need, why in ((r"\bMIT\b", "the MIT License"), (r"\bGOALCUP\.md\b", "a GOALCUP.md at the root"),
                      (r"\bpush", "pushing to main often")):
        if not re.search(need, text, re.I):
            warnings.append(f"the prompt does not ask for {why}")
    if re.search(r"<[^<>]{2,300}>", text):
        errors.append("a `<...>` placeholder is still in the prompt")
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
        (fake_kit / "persist" / "SKILL.md").write_text(
            "### The board\nboard\n## Next\n" + "\n".join(old for old, _ in NO_BOARD))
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
        assert settings["attribution"] == NO_CREDIT
        assert len(settings["hooks"]["PreToolUse"]) == 2 and len(settings["hooks"]["Stop"]) == 1
        assert (home / "skills" / "agent-kit" / MARKER).exists()
        actions, warnings = install(out, home)
        assert "already" in actions[-1] and len(read_json(home / "settings.json")["hooks"]["PreToolUse"]) == 2
        assert any("other" in w for w in warnings) and not any("defaultMode" in w for w in warnings)
        for broken in ('{"permissions": {},}', "[]"):
            (home / "settings.json").write_text(broken)
            try:
                install(out, home)
                raise AssertionError("install over unreadable settings")
            except SystemExit:
                assert (home / "settings.json").read_text() == broken
        (home / "settings.json").write_text("{}")
        edited = out / "skills" / "goalcup-run" / "SKILL.md"
        original = edited.read_text()
        edited.write_text(original + "extra")
        (out / "skills" / "new.md").write_text("x")
        assert len(check_kit(out)[0]) == 2
        edited.write_text(original)
        (out / "skills" / "new.md").unlink()
        assert check_kit(out)[0] == []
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
        assert any("placeholder" in w for w in check_prompt(good + "Goal: <one-sentence product>")[1])
        assert any("MIT" in w for w in check_prompt("Commit and push often. Keep GOALCUP.md current.")[2])
        template = (SKILL_DIR / "references" / "prompt-template.md").read_text(encoding="utf-8")
        block = re.search(r"```text\n(.*?)```", template, re.S)[1]
        _, errors, warnings = check_prompt(re.sub(r"<[^<>]+>", "filled", block))
        assert (errors, warnings) == ([], []), (errors, warnings)

        shipped = tmp / "shipped"
        (shipped / "plans").mkdir(parents=True)
        (shipped / "plans" / "SKILL.md").write_text("---\nname: plans\n---\nsee [cost](../agent-kit/SKILL.md) and [x](../missing/SKILL.md)")
        (shipped / "software-engineer" / "scripts").mkdir(parents=True)
        (shipped / "software-engineer" / "SKILL.md").write_text("---\nname: software-engineer\n---\n")
        (shipped / "software-engineer" / NO_COMMENTS.relative_to("software-engineer")).write_text("print()")
        (shipped / "security-team").mkdir()
        (shipped / "security-team" / "SKILL.md").write_text("---\nname: s\ndisable-model-invocation: true\n---\n")
        (shipped / "locked").mkdir()
        (shipped / "locked" / "SKILL.md").write_text("---\nname: l\ndisable-model-invocation: true\n---\n")
        for bad in (["security-team"], ["agent-kit"], ["locked"], ["nope"], ["../shipped/plans"]):
            try:
                extra_skills(bad, shipped)
                raise AssertionError(f"accepted {bad}")
            except SystemExit:
                pass
        try:
            extra_skills(["plans"], shipped, no_comments=True)
            raise AssertionError("no-comments hook without software-engineer")
        except SystemExit:
            pass
        wide, _, _, _ = build(tmp / "wide", allow_dirty=True, agent_kit=fake_kit, shipped=shipped,
                              extras=["plans", "software-engineer", "plans"], no_comments=True)
        wide_manifest = (wide / MANIFEST).read_text()
        assert "with: plans, software-engineer" in wide_manifest and "hooks: kit, no-comments" in wide_manifest
        plans_page = (wide / "skills" / "plans" / "SKILL.md").read_text()
        assert "](../agent-kit/SKILL.md)" in plans_page and "../missing" not in plans_page
        wide_home = tmp / "wide-home"
        wide_home.mkdir()
        install(wide, wide_home)
        post = read_json(wide_home / "settings.json")["hooks"]["PostToolUse"]
        assert len(post) == 1 and "no_comments.py" in post[0]["hooks"][0]["command"]
        assert (wide_home / "skills" / "software-engineer" / NO_COMMENTS.relative_to("software-engineer")).exists()

        (wide_home / "skills" / "mine").mkdir()
        before = read_json(wide_home / "settings.json")
        before["attribution"] = {"commit": "mine"}
        before["hooks"]["PostToolUse"].append({"hooks": [{"type": "command", "command": "mine"}]})
        (wide_home / "settings.json").write_text(json.dumps(before))
        install(out, wide_home, dry_run=True)
        assert (wide_home / "skills" / "plans").exists() and read_json(wide_home / "settings.json") == before
        install(out, wide_home)
        assert {p.name for p in (wide_home / "skills").iterdir()} == {"agent-kit", "goalcup-run", "mine"}
        assert read_json(wide_home / "settings.json")["attribution"] == {"commit": "mine"}
        after = read_json(wide_home / "settings.json")["hooks"]
        assert [h["command"] for g in after["PostToolUse"] for h in g["hooks"]] == ["mine"]
        assert len(after["Stop"]) == 1 and len(after["PreToolUse"]) == 2

        real, _, _, _ = build(tmp / "real", allow_dirty=True, extras=["design"])
        design = real / "skills" / "design"
        assert (design / "core" / "scripts" / "glance.py").is_file()
        assert not any(p.name in PAGE_ONLY for p in design.rglob("*"))
        assert sum(p.stat().st_size for p in design.rglob("*") if p.is_file()) < 500_000
        text = (real / "skills" / "agent-kit" / "persist" / "SKILL.md").read_text(encoding="utf-8")
        assert "podman" not in text and "Paperclip" not in text and "[`../cost`](../cost/SKILL.md)" in text
        for page in (real / "skills").rglob("*.md"):
            for link in LINK.finditer(page.read_text(encoding="utf-8")):
                assert not link[2] or (page.parent / link[2]).exists(), (page, link[0])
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
    b.add_argument("--with", dest="extras", action="append", default=[], metavar="SKILL")
    b.add_argument("--no-comments-hook", action="store_true")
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
        out, count, commit, dirty = build(args.out, args.allow_dirty, args.force, extras=args.extras,
                                          no_comments=args.no_comments_hook)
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
        size, errors, warnings = check_prompt(Path(args.file).read_text())  # NOSONAR
        print(f"{size} characters")
        return show(errors, warnings, "prompt ok")
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
