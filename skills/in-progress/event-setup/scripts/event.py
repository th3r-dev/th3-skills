#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Turn an event's official rules into checked rules an agent can follow.

  event.py new DIR --name NAME --url RULES_URL      # a blank event.toon to fill from the saved rules
  event.py check DIR                                # every quote is in the rules text, every area is covered
  event.py skill DIR --out SKILLS_DIR               # write event-run/SKILL.md, the rules the agent keeps
  event.py repo DIR --repo REPO                     # files, branch, first commit, pushed work, tracked secrets
  event.py --selftest

DIR holds event.toon and the saved rules text. Run it from a folder that holds every path you pass.
Exit codes: 0 clean, 1 problems found, 2 wrong usage.
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

EVENT = "event.toon"
COLUMNS = ["area", "verdict", "do", "quote", "source"]
AREAS = {
    "time": "start, deadline, time zone, late work",
    "people": "who may enter, team size",
    "ai": "which AI tools and agents, and how many",
    "human": "what a person may do while an agent works",
    "prior": "code, designs and setup made before the start",
    "licence": "the licence asked for, who owns the result",
    "repo": "where the code lives, public or private, history",
    "submit": "what to hand in, where, by when",
    "judging": "what is scored and by whom",
    "data": "what is recorded or published, keys and private data",
}
VERDICTS = {"must": "Must", "never": "Never", "may": "Allowed", "ask": "Not settled"}
FIELDS = ["event", "rules_url", "rules_file", "read_on", "starts", "ends", "branch", "fresh_start", "unattended"]
TABLE = re.compile(r"(\w+)\[(\d+)\](?:\{([^}]*)\})?:(.*)")


def inside_work(p, what="path"):
    """CLI paths come from an agent, so this script only reads and writes inside the folder it runs in."""
    root = os.path.realpath(os.getcwd())
    full = os.path.realpath(os.path.join(root, os.path.expanduser(str(p))))
    if full != root and not full.startswith(root + os.sep):
        raise SystemExit(f"{what} {p!r} is outside the working folder {root}; run the script from a folder that holds it")
    return Path(full)


def cells(line):
    return next(csv.reader([line], escapechar="\\", doublequote=False, skipinitialspace=True), [])


def parse(text):
    """The part of TOON this file uses: `key: value`, `key[n]: a,b` and `key[n]{cols}:` with indented rows."""
    data, lines, at = {}, text.splitlines(), 0
    while at < len(lines):
        line = lines[at]
        at += 1
        if not line.strip():
            continue
        table = TABLE.fullmatch(line)
        if table:
            name, count, columns, rest = table[1], int(table[2]), table[3], table[4]
            if not columns:
                data[name] = cells(rest.strip())
            else:
                rows = []
                while at < len(lines) and lines[at].startswith("  "):
                    rows.append(cells(lines[at].strip()))
                    at += 1
                names = columns.split(",")
                wrong = [r for r in rows if len(r) != len(names)]
                if wrong:
                    raise ValueError(f"{name}: a row has {len(wrong[0])} cells, not {len(names)}: {wrong[0][:3]}")
                data[name] = [dict(zip(names, r)) for r in rows]
            if len(data[name]) != count:
                raise ValueError(f"{name}[{count}] holds {len(data[name])} entries")
            continue
        key, colon, value = line.partition(":")
        if not colon:
            raise ValueError(f"not `key: value`: {line!r}")
        data[key.strip()] = value.strip().strip('"')
    return data


def moment(value):
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return when if when.tzinfo else None


def plain(text):
    """Text without markdown marks and line breaks, so a quote matches however the rules are wrapped."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*_`>#|]", "", text)).strip().lower()


def rule_problems(rule, rules_text):
    where = f"{rule['area']}: {rule['do'][:60]}"
    if rule["area"] not in AREAS:
        return [f"{where}: unknown area, use one of {', '.join(AREAS)}"]
    if rule["verdict"] not in VERDICTS:
        return [f"{where}: unknown verdict, use one of {', '.join(VERDICTS)}"]
    if not rule["do"]:
        return [f"{where}: says nothing to do"]
    if not rule["quote"]:
        return [] if rule["verdict"] == "ask" else [f"{where}: no quote; a rule without one is a guess, mark it `ask`"]
    return [] if plain(rule["quote"]) in rules_text else [f"{where}: the quote is not in the rules text"]


def check(data, rules_text):
    problems = [f"{f}: missing" for f in FIELDS if not data.get(f)]
    starts, ends = moment(data.get("starts")), moment(data.get("ends"))
    for name, when in (("starts", starts), ("ends", ends)):
        if data.get(name) and not when:
            problems.append(f"{name}: give a date and time with its zone, such as 2027-01-23T00:00:00Z")
    if starts and ends and ends <= starts:
        problems.append("ends is not after starts")
    rules, text = data.get("rules") or [], plain(rules_text)
    if rules and set(rules[0]) != set(COLUMNS):
        return problems + [f"rules needs the columns {', '.join(COLUMNS)}"]
    for rule in rules:
        problems += rule_problems(rule, text)
    covered = {r["area"] for r in rules}
    problems += [f"{a}: no rule ({AREAS[a]}); if the rules are silent, add an `ask` row" for a in AREAS if a not in covered]
    return problems


def load(folder):
    path = folder / EVENT
    if not path.is_file():
        raise SystemExit(f"no {path}; start with `event.py new`")
    try:
        data = parse(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise SystemExit(f"{path}: {e}") from None
    saved = folder / Path(data.get("rules_file") or "rules.md").name
    if not saved.is_file():
        raise SystemExit(f"no {saved}; save the official rules text there first ({data.get('rules_url')})")
    return data, saved.read_text(encoding="utf-8")


def blank(name, url):
    rows = "\n".join(f'  {a},ask,"{hint}","",""' for a, hint in AREAS.items())
    today = datetime.now(timezone.utc).date().isoformat()
    return (f"event: {name}\nrules_url: {url}\nrules_file: rules.md\nread_on: {today}\nstarts: \nends: \nbranch: main\n"
            f"fresh_start: yes\nunattended: no\nfiles[1]: README.md\nrules[{len(AREAS)}]{{{','.join(COLUMNS)}}}:\n{rows}\n")


def render(data):
    """The skill the agent follows during the event."""
    name = data["event"]
    out = ["---", "name: event-run",
           "description: " + json.dumps(f"The rules of {name}, for the agent working in it. Use WHENEVER you start, push, "
                                        "submit or plan work for this event, and before any step that could break a rule.",
                                        ensure_ascii=False), "---", "", f"# Inside {name}", "",
           f"From the [official rules]({data['rules_url']}), read on {data['read_on']}. Runs {data['starts']} to "
           f"{data['ends']}; the judged branch is `{data['branch']}`. These rules win over every other skill.", ""]
    for verdict, title in VERDICTS.items():
        rows = [r for r in data["rules"] if r["verdict"] == verdict]
        if not rows:
            continue
        out += [f"## {title}", ""]
        if verdict == "ask":
            out += ["Nobody has answered these. Take the stricter reading until an organizer does.", ""]
        out += [f"- **{r['area']}:** {r['do']}" + (f" (\"{r['quote']}\", {r['source']})" if r["quote"] else "") for r in rows]
        out.append("")
    files = ", ".join(f"`{f}`" for f in data.get("files") or [])
    out += ["## Before every push", "", f"- These files exist and are current: {files or 'none asked for'}.",
            "- No key, token or `.env` file is in the commit.", f"- The work lands on `{data['branch']}` before {data['ends']}.", ""]
    if data["unattended"] == "yes":
        out += ["Nobody may answer you: decide, log the choice and go on. agent-kit's `persist` does this.", ""]
    return "\n".join(out)


def git(repo, *args):
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def repo_problems(data, repo, now):
    if git(repo, "rev-parse", "--git-dir") is None:
        return [f"{repo} is not a Git repository"]
    branch = data["branch"]
    if git(repo, "rev-parse", "--verify", "--quiet", branch) is None:
        return [f"no branch `{branch}` with commits, and that is the one judged"]
    problems = []
    tracked = (git(repo, "ls-tree", "-r", "--name-only", branch) or "").splitlines()
    problems += [f"{f}: not on {branch}" for f in data.get("files") or [] if f not in tracked]
    problems += [f"{f}: an env file is committed" for f in tracked
                 if re.fullmatch(r"\.env(\..+)?", Path(f).name) and not f.endswith((".example", ".sample"))]
    first = moment((git(repo, "log", "--reverse", "--format=%cI", branch) or "").split("\n")[0])
    starts, ends = moment(data["starts"]), moment(data["ends"])
    if data["fresh_start"] == "yes" and first and starts and first < starts:
        problems.append(f"the first commit ({first.isoformat()}) is before the start; the rules ask for a fresh build")
    remote = git(repo, "rev-parse", "--verify", "--quiet", f"origin/{branch}")
    ahead = git(repo, "rev-list", "--count", f"origin/{branch}..{branch}") if remote else None
    if ahead != "0":
        problems.append(f"{ahead or 'all'} commit(s) on {branch} are not pushed")
    if git(repo, "status", "--porcelain"):
        problems.append("there are uncommitted changes")
    if ends and now > ends:
        problems.append("the deadline has passed")
    return problems


def finish(problems, ok):
    for p in problems:
        print(f"FAIL {p}")
    print(f"{len(problems)} problem(s)" if problems else ok)
    return 1 if problems else 0


def selftest():
    assert plain("**One** [prompt](x)\n  only") == "one prompt only"
    assert parse('a: b: c\nn[2]: x,y\nt[1]{p,q}:\n  1,"say \\"hi\\", ok"\n') == {
        "a": "b: c", "n": ["x", "y"], "t": [{"p": "1", "q": 'say "hi", ok'}]}
    for bad in ("t[2]{p}:\n  1\n", "t[1]{p,q}:\n  1\n", "loose"):
        try:
            parse(bad)
            raise AssertionError(bad)
        except ValueError:
            continue
    rules_text = "Teams of **up to four**.\nWork must be\nnew. MIT licence."
    fresh = parse(blank("Demo", "https://example.test/rules"))
    assert check(fresh, rules_text) == ["starts: missing", "ends: missing"]
    data = {**fresh, "starts": "2027-01-01T00:00:00Z", "ends": "2027-01-03T00:00:00+07:00", "files": ["LICENSE"]}
    assert check(data, rules_text) == []
    row = {"area": "people", "verdict": "must", "do": "Keep the team to four", "quote": "teams of up to four", "source": "Teams"}
    rest = [r for r in data["rules"] if r["area"] != "people"]
    data["rules"] = [row, *rest]
    assert check(data, rules_text) == []
    for change, word in (({"quote": "teams of five"}, "not in the rules"), ({"quote": ""}, "guess"),
                         ({"verdict": "maybe"}, "verdict"), ({"area": "food"}, "area")):
        assert any(word in p for p in check({**data, "rules": [{**row, **change}, *rest]}, rules_text)), change
    assert any("people: no rule" in p for p in check({**data, "rules": rest}, rules_text))
    assert any("not after" in p for p in check({**data, "ends": "2026-01-01T00:00:00Z"}, rules_text))
    assert any("zone" in p for p in check({**data, "starts": "2027-01-01"}, rules_text))
    page = render(data)
    assert "## Must" in page and "Keep the team to four" in page and "## Not settled" in page and "## Never" not in page
    with tempfile.TemporaryDirectory() as tmp:
        repo, remote = Path(tmp) / "repo", Path(tmp) / "remote"
        assert repo_problems(data, Path(tmp), moment(data["starts"])) != []
        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        when = moment("2027-01-02T00:00:00Z")

        def commit(date):
            git(repo, "add", "-A")
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.test",
                            "-c", "commit.gpgsign=false", "commit", "-q", "--amend" if git(repo, "log") else "--allow-empty",
                            "-m", "x"], check=True, env={**os.environ, "GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date})

        (repo / ".env.local").write_text("x")
        commit("2026-12-01T00:00:00Z")
        found = " ".join(repo_problems(data, repo, when))
        assert all(w in found for w in ("LICENSE", ".env.local", "before the start", "not pushed")), found
        (repo / ".env.local").unlink()
        (repo / "LICENSE").write_text("MIT")
        commit("2027-01-01T10:00:00Z")
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "-u", "origin", "main")
        assert repo_problems(data, repo, when) == [], repo_problems(data, repo, when)
        assert repo_problems(data, repo, moment("2027-02-01T00:00:00Z")) == ["the deadline has passed"]
    print("selftest ok")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--selftest", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    for name in ("new", "check", "skill", "repo"):
        sub.add_parser(name).add_argument("dir")
    sub.choices["new"].add_argument("--name", required=True)
    sub.choices["new"].add_argument("--url", required=True)
    sub.choices["skill"].add_argument("--out", required=True)
    sub.choices["repo"].add_argument("--repo", required=True)
    args = p.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.cmd:
        p.print_help()
        return 2
    folder = inside_work(args.dir, "event folder")
    if args.cmd == "new":
        path = folder / EVENT
        if path.exists():
            raise SystemExit(f"{path} exists; edit it instead")
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(blank(args.name, args.url), encoding="utf-8")
        print(f"wrote {path}; save the official rules as {folder / 'rules.md'} and fill one row per rule")
        return 0
    data, rules_text = load(folder)
    problems = check(data, rules_text)
    if args.cmd == "check" or problems:
        for rule in data.get("rules") or []:
            if rule.get("verdict") == "ask":
                print(f"ask  {rule['area']}: {rule['do']}")
        return finish(problems, f"{len(data['rules'])} rules checked against {data['rules_file']}")
    if args.cmd == "repo":
        return finish(repo_problems(data, inside_work(args.repo, "repository"), datetime.now(timezone.utc)), "repository ready")
    page = inside_work(args.out, "skills folder") / "event-run" / "SKILL.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(render(data), encoding="utf-8")
    print(f"wrote {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
