#!/usr/bin/env python3
"""Find, or strip, comments in code. The rule: no comments; names and structure carry the meaning.

Kept, because a tool reads them: shebang, Python encoding line, the PEP 723 `# /// script` block,
lint and type pragmas (noqa, type: ignore, pragma: no cover, pylint, fmt, isort, nosec, NOSONAR,
eslint-disable, @ts-*, prettier-ignore, c8/istanbul ignore, /// <reference>, Luau --!strict,
selene, stylua, shellcheck) and license notices (SPDX, Copyright). Docstrings are documentation, not comments.

Languages: .py, .js .mjs .cjs .jsx .ts .tsx, .lua .luau, .sh .bash.

Run:
  uv run --no-project python no_comments.py [paths ...]    check (default: every tracked code file)
  uv run --no-project python no_comments.py --fix [paths]   strip them in place
  uv run --no-project python no_comments.py --hook          Claude Code PostToolUse hook (JSON on stdin);
                                                            a `.allow-comments` file in the project root turns it off.
                                                            After Bash it checks only the lines the command added to files
                                                            in the session's git repo, committed by that command or not
  uv run --no-project python no_comments.py --allow 'PROJ-\\d+' ...  keep comments that match a regex (repeatable)
  uv run --no-project python no_comments.py --selftest
Exit 1 (2 with --hook) when a comment is found, 2 when a named path is missing or outside the current folder.
"""
import io
import json
import os
import re
import subprocess
import sys
import time
import tokenize
from pathlib import Path

LANG = {".py": "py", ".js": "js", ".mjs": "js", ".cjs": "js", ".jsx": "js", ".ts": "js", ".tsx": "js",
        ".lua": "lua", ".luau": "lua", ".sh": "sh", ".bash": "sh"}

ALLOW = {
    "py": re.compile(r"#\s*(noqa(:\s*[A-Z]+\d+(\s*,\s*[A-Z]+\d+)*)?|type:\s*ignore(\[[\w, -]+\])?"
                     r"|pragma:\s*no\s*(cover|branch)|pylint:\s*disable=[\w,-]+|fmt:\s*(on|off|skip)"
                     r"|isort:\s*skip(_file)?|nosec(\s+B\d+(,\s*B\d+)*)?|NOSONAR)(?=\s|$)"),
    "js": re.compile(r"(//|/\*)\s*(eslint-disable|eslint-enable|@ts-(ignore|expect-error|nocheck|check)"
                     r"|prettier-ignore|c8 ignore|istanbul ignore|global\s)|///\s*<reference\s"),
    "lua": re.compile(r"--!\w+\s*$|--\s*(selene:|stylua:\s*ignore)"),
    "sh": re.compile(r"#\s*shellcheck\s+\w+="),
}
PEP723_OPEN = re.compile(r"#\s*/// [a-z][a-z0-9-]*\s*$")
PEP723_CLOSE = re.compile(r"#\s*///\s*$")


def python_spans(text):
    lines = text.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    spans, in_block = [], False
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type != tokenize.COMMENT:
            continue
        row, col = tok.start
        body = tok.string
        if in_block:
            in_block = not PEP723_CLOSE.match(body)
            continue
        if col == 0 and PEP723_OPEN.match(body):
            in_block = True
            continue
        if row == 1 and col == 0 and body.startswith("#!"):
            continue
        if row <= 2 and col == 0 and re.match(r"#.*coding[:=]", body):
            continue
        start = offsets[row - 1] + col
        pragma = ALLOW["py"].match(body)
        if pragma:
            if not body[pragma.end():].strip():
                continue
            start += pragma.end()
        spans.append((start, offsets[row - 1] + col + len(body)))
    return spans


def _string_end(text, i, quote):
    n = len(text)
    i += 1
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == quote or (c == "\n" and quote in "'\""):
            return i + 1
        i += 1
    return n


def _lua_long(text, i):
    m = re.match(r"\[(=*)\[", text[i:])
    if not m:
        return None
    close = "]" + m.group(1) + "]"
    end = text.find(close, i + len(m.group(0)))
    return len(text) if end < 0 else end + len(close)


REGEX_BEFORE = set("(,=:[!&|?{};+-*%<>~^")


def js_spans(text):
    spans, i, n, last = [], 0, len(text), ""
    while i < n:
        c, two = text[i], text[i:i + 2]
        if two == "//":
            end = text.find("\n", i)
            end = n if end < 0 else end
            spans.append((i, end))
            i = end
        elif two == "/*":
            end = text.find("*/", i + 2)
            end = n if end < 0 else end + 2
            spans.append((i, end))
            i = end
        elif c in "'\"`":
            i = _string_end(text, i, c)
            last = "a"
        elif c == "/" and (last in REGEX_BEFORE or last == "" or re.search(r"\b(return|typeof|case|in|of)\s*$", text[max(0, i - 8):i])):
            j, in_class = i + 1, False
            while j < n and text[j] != "\n":
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "[":
                    in_class = True
                elif text[j] == "]":
                    in_class = False
                elif text[j] == "/" and not in_class:
                    break
                j += 1
            i = j + 1
            last = "a"
        else:
            if not c.isspace():
                last = c
            i += 1
    return [s for s in spans if not ALLOW["js"].match(text[s[0]:s[1]])]


def lua_spans(text):
    spans, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("--", i):
            end = _lua_long(text, i + 2)
            if end is None:
                end = text.find("\n", i)
                end = n if end < 0 else end
            spans.append((i, end))
            i = end
        elif c in "'\"`":
            i = _string_end(text, i, c)
        elif c == "[":
            i = _lua_long(text, i) or i + 1
        else:
            i += 1
    return [s for s in spans if not ALLOW["lua"].match(text[s[0]:s[1]])]


def sh_spans(text):
    spans, i, n, heredoc = [], 0, len(text), None
    while i < n:
        if heredoc:
            end = text.find("\n", i)
            end = n if end < 0 else end
            if text[i:end].strip() == heredoc:
                heredoc = None
            i = end + 1
            continue
        c = text[i]
        if c == "\\":
            i += 2
        elif c in "'\"":
            i = _string_end(text, i, c) if c == '"' else (text.find("'", i + 1) + 1 or n)
        elif c == "<" and text.startswith("<<", i):
            m = re.match(r"<<-?\s*['\"]?(\w+)['\"]?", text[i:])
            if m:
                heredoc = m.group(1)
                eol = text.find("\n", i)
                eol = n if eol < 0 else eol
                hash_at = _sh_hash(text, i + len(m.group(0)), eol)
                if hash_at is not None:
                    spans.append((hash_at, eol))
                i = eol + 1
            else:
                i += 2
        elif c == "#" and (i == 0 or text[i - 1] in " \t\n;|&(") and not (i == 0 and text.startswith("#!")):
            end = text.find("\n", i)
            end = n if end < 0 else end
            spans.append((i, end))
            i = end
        else:
            i += 1
    return [s for s in spans if not ALLOW["sh"].match(text[s[0]:s[1]])]


def _sh_hash(text, start, end):
    quote = None
    for k in range(start, end):
        ch = text[k]
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (k == start or text[k - 1] in " \t;|&("):
            return k
    return None


LEGAL = re.compile(r"SPDX-License-Identifier|Copyright \(c\)", re.I)


SPANS = {"py": python_spans, "js": js_spans, "lua": lua_spans, "sh": sh_spans}


def inside_cwd(path):
    base = os.path.realpath(os.getcwd())
    full = os.path.realpath(path)
    return full if full == base or full.startswith(base + os.sep) else None


def find(path, text=None, allow=()):
    lang = LANG.get(Path(path).suffix)
    if not lang:
        return []
    if text is None:
        safe = inside_cwd(path)
        if not safe:
            return []
        text = Path(safe).read_text(encoding="utf-8")
    try:
        return [s for s in SPANS[lang](text)
                if not LEGAL.search(text[s[0]:s[1]]) and not any(a.search(text[s[0]:s[1]]) for a in allow)]
    except (tokenize.TokenError, SyntaxError):
        return []


def strip(text, spans):
    for s, e in sorted(spans, reverse=True):
        ls = text.rfind("\n", 0, s) + 1
        le = text.find("\n", e)
        le = len(text) if le < 0 else le
        before, after = text[ls:s], text[e:le]
        if not before.strip() and not after.strip():
            text = text[:ls] + text[le + 1:]
        elif not after.strip():
            text = text[:ls] + before.rstrip() + text[le:]
        else:
            text = text[:s] + text[e:]
    return text


def tracked(root):
    out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout
    return [root / f for f in out.splitlines() if Path(f).suffix in LANG]


def report(path, text, spans):
    for s, e in spans:
        line = text.count("\n", 0, s) + 1
        yield f"{path}:{line}: {text[s:e].strip()[:100]}"


def run(paths, fix, allow=()):
    found = []
    for p in paths:
        safe = inside_cwd(p)
        if not safe or Path(safe).suffix not in LANG or not Path(safe).is_file():
            continue
        p = Path(safe)
        text = p.read_text(encoding="utf-8")
        spans = find(p, text, allow)
        if not spans:
            continue
        if fix:
            p.write_text(strip(text, spans), encoding="utf-8")
        found.extend(report(p, text, spans))
    return found


def unchecked(paths):
    return [str(p) for p in paths if not inside_cwd(p) or not Path(p).is_file()]


ALLOW_FILE = ".allow-comments"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
COMMITS = re.compile(r"\bgit\b[^\n;&|]*\bcommit\b")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", re.M)
READ_ONLY = re.compile(r"(cd|ls|pwd|cat|head|tail|wc|grep|rg|which|echo|stat|file|du|df|ps|pgrep|lsof|"
                       r"git (status|diff|log|show|fetch|branch --list|rev-parse|ls-files|worktree list)|"
                       r"gh (issue|pr|run) (view|list|diff|checks))(\s[^<>`$()]*)?")
WRITES = re.compile(r"(^|\s)(-exec|-delete|-o|--output|-i|--in-place|--pre|tee)(\s|=|$)")
DEFAULT_COMMAND_MS = 10_000
CLOCK_SLACK_SECONDS = 2


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout if done.returncode == 0 else None


def added_line_numbers(root, base, name):
    diff = git(root, "diff", "-U0", "--no-color", "--no-ext-diff", base, "--", name) or ""
    return {n for start, count in HUNK.findall(diff) for n in range(int(start), int(start) + int(count or 1))}


def read_only(command):
    """True when every part of the command only reads, so it cannot have added a comment to a file."""
    parts = [p.strip() for p in re.split(r"&&|\|\||[;&|\n]", command)]
    return all(p and READ_ONLY.fullmatch(p) and not WRITES.search(p) for p in parts)


def written_by_command(event, allow=(), cwd=None):
    if read_only(event["tool_input"]["command"]):
        return []
    top = git(cwd or os.getcwd(), "rev-parse", "--show-toplevel")
    if not top:
        return []
    root = Path(top.rstrip("\n"))
    base = "HEAD~1" if COMMITS.search(event["tool_input"]["command"]) else "HEAD"
    if git(root, "rev-parse", "--verify", "--quiet", base) is None:
        base = EMPTY_TREE
    untracked = set((git(root, "ls-files", "-o", "--exclude-standard", "-z") or "").split("\0"))
    changed = set((git(root, "diff", "--name-only", "--no-ext-diff", "-z", base) or "").split("\0"))
    since = time.time() - (event.get("duration_ms") or DEFAULT_COMMAND_MS) / 1000 - CLOCK_SLACK_SECONDS
    found = []
    for name in sorted(untracked | changed):
        path = root / name
        if path.suffix not in LANG or path.is_symlink() or not path.is_file() or path.stat().st_mtime < since:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        spans = find(path, text, allow)
        if spans and name not in untracked:
            added = added_line_numbers(root, base, name)
            spans = [(s, e) for s, e in spans
                     if added.intersection(range(text.count("\n", 0, s) + 1, text.count("\n", 0, e) + 2))]
        found.extend(report(path, text, spans))
    return found


def allowed_here():
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    return (root / ALLOW_FILE).exists()


def hook(stdin, allow=()):
    if allowed_here():
        return 0
    try:
        event = json.load(stdin)
    except ValueError:
        return 0
    tool_input = event.get("tool_input") or {}
    path = (event.get("tool_response") or {}).get("filePath") or tool_input.get("file_path") or tool_input.get("notebook_path")
    if path:
        found = run([path], fix=False, allow=allow)
    elif tool_input.get("command"):
        found = written_by_command(event, allow)
    else:
        return 0
    if not found:
        return 0
    print("No comments in code (software-engineer rule). Remove these, let names carry the meaning:", file=sys.stderr)
    print("\n".join(found), file=sys.stderr)
    return 2


def selftest_bash(repo):
    repo.mkdir()
    code = repo / "app.mjs"

    def after(command, **extra):
        return written_by_command({"tool_input": {"command": command}, **extra}, cwd=repo)

    def commit():
        git(repo, "add", "-A")
        assert git(repo, "-c", "user.name=t", "-c", "user.email=t", "-c", "commit.gpgsign=false",
                   "commit", "--no-verify", "-qm", "x") is not None

    assert git(repo, "init", "-q") is not None
    code.write_text("// first\nlet a = 1;\n", encoding="utf-8")
    assert len(after("cat > app.mjs")) == 1
    commit()
    assert len(after("cat > app.mjs && git commit -qm x")) == 1
    assert after("ls") == []
    code.write_text("// first\nlet a = 1;\nlet b = 2; // second\n", encoding="utf-8")
    assert [f.rsplit(": ", 1)[1] for f in after("sed -i app.mjs")] == ["// second"]
    commit()
    assert [f.rsplit(": ", 1)[1] for f in after("python edit.py; git add -A && git commit -qm x")] == ["// second"]
    code.write_text("let c = 3; // third\n", encoding="utf-8")
    event = {"tool_input": {"command": "cat > app.mjs"}}
    here = os.getcwd()
    os.chdir(repo)
    try:
        assert hook(io.StringIO(json.dumps(event))) == 2
    finally:
        os.chdir(here)
    os.utime(code, (1, 1))
    assert after("true") == []


def selftest():
    py = '#!/usr/bin/env python3\n# /// script\n# dependencies = []\n# ///\n"""Doc stays."""\nimport os  # noqa: F401\n# a what-comment\nx = "# not a comment"  # trailing\nif x:\n    # inside\n    y = 1  # type: ignore\n'
    spans = python_spans(py)
    assert [py[s:e] for s, e in spans] == ["# a what-comment", "# trailing", "# inside"], spans
    assert strip(py, spans) == '#!/usr/bin/env python3\n# /// script\n# dependencies = []\n# ///\n"""Doc stays."""\nimport os  # noqa: F401\nx = "# not a comment"\nif x:\n    y = 1  # type: ignore\n'
    prose = "import os  # noqa: E402  the reason\n"
    assert strip(prose, python_spans(prose)) == "import os  # noqa: E402\n"
    js = "const u = 'http://x'; // why\n/* block */\nconst r = /\\/\\/[a/]+/g;\n// eslint-disable-next-line no-undef\nlet s = `a // b`;\nf(a /* mid */, b)\n"
    got = [js[s:e] for s, e in js_spans(js)]
    assert got == ["// why", "/* block */", "/* mid */"], got
    assert strip(js, js_spans(js)) == "const u = 'http://x';\nconst r = /\\/\\/[a/]+/g;\n// eslint-disable-next-line no-undef\nlet s = `a // b`;\nf(a , b)\n"
    lua = '--!strict\nlocal s = "-- no" -- yes\n--[[ long\nblock ]]\nlocal t = [[ -- no ]]\n-- selene: allow(unused_variable)\n'
    assert [lua[s:e] for s, e in lua_spans(lua)] == ["-- yes", "--[[ long\nblock ]]"], lua_spans(lua)
    assert strip(lua, lua_spans(lua)) == '--!strict\nlocal s = "-- no"\nlocal t = [[ -- no ]]\n-- selene: allow(unused_variable)\n'
    sh = '#!/bin/sh\n# say hi\necho "#1 $#" ${#x} # tail\ncat <<EOF  # doc\n# kept, heredoc body\nEOF\n# shellcheck disable=SC2086\n'
    assert [sh[s:e] for s, e in sh_spans(sh)] == ["# say hi", "# tail", "# doc"], sh_spans(sh)
    assert strip(sh, sh_spans(sh)) == '#!/bin/sh\necho "#1 $#" ${#x}\ncat <<EOF\n# kept, heredoc body\nEOF\n# shellcheck disable=SC2086\n'
    assert find("x.md", "# heading") == []
    assert unchecked([__file__ + ".missing", os.path.dirname(os.getcwd())]) == [__file__ + ".missing", os.path.dirname(os.getcwd())]
    assert inside_cwd(os.path.join(os.getcwd(), "x.py")) and inside_cwd("/") in (None, os.path.realpath("/"))
    ticket = "x = 1  # PROJ-123 rounding\n# plain\n"
    assert [ticket[s:e] for s, e in find("t.py", ticket, [re.compile(r"PROJ-\d+")])] == ["# plain"]
    assert parse_args(["--allow", "A-1", "f.py", "--fix"]) == ({"--fix"}, ["A-1"], ["f.py"])
    assert hook(io.StringIO("not json")) == 0
    for command in ("ls -la", "git status && git diff --stat", "cd /tmp && grep -rn x . | head", "gh pr view 3"):
        assert read_only(command), command
    for command in ("ls > out.txt", "cat <<EOF > a.py", "sed -i s/a/b/ f.py", "find . -delete", "cat a | tee b.py",
                    "echo $(touch x)", "git diff --output=x.py", "uv run x.py", "git commit -m x", "",
                    "ls & uv run x.py", "git status & sh x.sh", "rg --pre ./x.sh y ."):
        assert not read_only(command), command
    assert hook(io.StringIO(json.dumps({"tool_input": {"file_path": "README.md"}}))) == 0
    import tempfile
    with tempfile.TemporaryDirectory(dir=os.getcwd()) as d:
        bad = Path(d) / "bad.py"
        bad.write_text("x = 1  # why\n", encoding="utf-8")
        event = json.dumps({"tool_input": {"file_path": str(bad)}})
        saved = os.environ.get("CLAUDE_PROJECT_DIR")
        os.environ["CLAUDE_PROJECT_DIR"] = d
        try:
            assert hook(io.StringIO(event)) == 2
            (Path(d) / ALLOW_FILE).write_text("", encoding="utf-8")
            assert hook(io.StringIO(event)) == 0
            (Path(d) / ALLOW_FILE).unlink()
            selftest_bash(Path(d) / "repo")
        finally:
            if saved is None:
                os.environ.pop("CLAUDE_PROJECT_DIR")
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = saved
    print("selftest ok")


def parse_args(argv):
    flags, allow, paths = set(), [], []
    it = iter(argv)
    for a in it:
        if a == "--allow":
            allow.append(next(it, ""))
        elif a.startswith("-"):
            flags.add(a)
        else:
            paths.append(a)
    return flags, allow, paths


def targets(paths):
    """The paths to check and the ones skipped; no paths means every tracked file of the repo."""
    if paths:
        return paths, unchecked(paths)
    root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())
    os.chdir(root)
    return tracked(root), []


def main(argv):
    flags, allow_src, paths = parse_args(argv)
    if flags & {"-h", "--help"}:
        print(__doc__)
        return 0
    unknown = flags - {"--selftest", "--hook", "--fix"}
    if unknown or "" in allow_src:
        print(f"unknown or incomplete option: {' '.join(sorted(unknown)) or '--allow'}; see --help", file=sys.stderr)
        return 2
    try:
        allow = [re.compile(a) for a in allow_src]
    except re.error as e:
        print(f"bad --allow regex: {e}", file=sys.stderr)
        return 2
    if "--selftest" in flags:
        selftest()
        return 0
    if "--hook" in flags:
        return hook(sys.stdin, allow)
    fix = "--fix" in flags
    paths, skipped = targets(paths)
    found = run(paths, fix, allow)
    if found or not skipped:
        print("\n".join(found) or "no comments")
    for path in skipped:
        print(f"not checked, missing or outside the current folder: {path}", file=sys.stderr)
    if fix:
        print(f"stripped {len(found)} comment(s)", file=sys.stderr)
    return exit_code(found, skipped, fix)


def exit_code(found, skipped, fix):
    """1 when comments were found and left, 2 when a path could not be checked, else 0."""
    if found and not fix:
        return 1
    return 2 if skipped else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
