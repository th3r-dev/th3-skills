"""Package and publish a version of the skills. Run from the repo root.

    uv run --no-project python scripts/release.py check             # versions agree, CHANGELOG.md has the section
    uv run --no-project python scripts/release.py build --out dist  # one zip per shipped skill, checksums, notes
    uv run --no-project python scripts/release.py publish           # GitHub release, only from CI on main
    uv run --no-project python scripts/release.py --selftest

The version lives in .claude-plugin/plugin.json and marketplace.json. publish does nothing when that
version is already released.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PLUGIN = ".claude-plugin/plugin.json"
MARKETPLACE = ".claude-plugin/marketplace.json"
CHANGELOG = "CHANGELOG.md"
SEMVER = re.compile(r"\d+\.\d+\.\d+")


def read_version(root):
    return json.loads((root / PLUGIN).read_text())["version"]


def section(root, version):
    """The text under '## <version>' in the changelog, up to the next version."""
    path = root / CHANGELOG
    text = path.read_text() if path.exists() else ""
    found = re.search(rf"^## {re.escape(version)}\b[^\n]*\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    return found.group(1).strip() if found else ""


def check(root):
    version = read_version(root)
    errors = []
    if not SEMVER.fullmatch(version):
        errors.append(f"{PLUGIN} version {version!r} is not X.Y.Z")
    for plugin in json.loads((root / MARKETPLACE).read_text())["plugins"]:
        if plugin["version"] != version:
            errors.append(f"{MARKETPLACE} has {plugin['version']}, {PLUGIN} has {version}")
    if not section(root, version):
        errors.append(f"{CHANGELOG} has no text under '## {version}'")
    return errors


def build(root, out):
    """Zip each skill in plugin.json from the committed files, then write checksums and notes."""
    version = read_version(root)
    out.mkdir(parents=True, exist_ok=True)
    zips = []
    for path in json.loads((root / PLUGIN).read_text())["skills"]:
        name = Path(path).name
        target = out.resolve() / f"{name}-{version}.zip"
        subprocess.run(
            ["git", "archive", "--format=zip", f"--prefix={name}/", "-o", str(target), f"HEAD:{path.removeprefix('./')}"],
            cwd=root, check=True,
        )
        zips.append(target)
    sums = out / "SHA256SUMS"
    sums.write_text("".join(f"{hashlib.sha256(z.read_bytes()).hexdigest()}  {z.name}\n" for z in zips))
    notes = out / "notes.md"
    notes.write_text(f"""{section(root, version)}

## Install this version

```
/plugin marketplace add th3r-dev/th3-skills@v{version}
/plugin install th3-skills@th3-skills
```

One skill: `npx skills@latest add 'th3r-dev/th3-skills#v{version}' --skill plans`

Each zip below holds one skill. Hooks, and links from one skill to another, work only in the full plugin.
""")
    return [*zips, sums], notes


def publish(root):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REF") != "refs/heads/main":
        sys.exit("publish runs only in GitHub Actions on main")
    tag = f"v{read_version(root)}"
    released = subprocess.run(
        ["gh", "release", "list", "--limit", "1000", "--json", "tagName", "--jq", ".[].tagName"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.split()
    if tag in released:
        print(f"::notice::{tag} is already released. Raise the version to publish a new one.")
        return
    with tempfile.TemporaryDirectory() as folder:
        assets, notes = build(root, Path(folder))
        subprocess.run(
            ["gh", "release", "create", tag, *map(str, assets), "--title", tag, "--notes-file", str(notes),
             "--target", os.environ["GITHUB_SHA"]],
            cwd=root, check=True,
        )


def selftest():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        skill = root / "skills/shipped/alpha"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("# alpha\n")
        (root / ".claude-plugin").mkdir()
        (root / PLUGIN).write_text(json.dumps({"version": "1.10.0", "skills": ["./skills/shipped/alpha"]}))
        (root / MARKETPLACE).write_text(json.dumps({"plugins": [{"version": "1.10.0"}]}))
        (root / CHANGELOG).write_text("# Changelog\n\n## 1.10.0 (today)\n\n- new\n\n## 1.1.0\n\n- old\n")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run([*git, "add", "-A"], cwd=root, check=True)
        subprocess.run([*git, "commit", "-qm", "x"], cwd=root, check=True)
        (skill / "untracked.txt").write_text("never ships")
        assert check(root) == []
        assert section(root, "1.10.0") == "- new"
        assert section(root, "1.1.0") == "- old"
        assets, notes = build(root, root / "dist")
        assert [a.name for a in assets] == ["alpha-1.10.0.zip", "SHA256SUMS"]
        files = [n for n in zipfile.ZipFile(assets[0]).namelist() if not n.endswith("/")]
        assert files == ["alpha/SKILL.md"], files
        assert "- new" in notes.read_text() and "- old" not in notes.read_text()
        (root / MARKETPLACE).write_text(json.dumps({"plugins": [{"version": "1.9.0"}]}))
        (root / CHANGELOG).write_text("# Changelog\n\n## 1.10.0\n\n## 1.1.0\n\n- old\n")
        assert len(check(root)) == 2, check(root)
    print("selftest ok")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("check", "build", "publish"))
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.command:
        parser.error("name a command")
    root = Path.cwd()
    errors = check(root)
    if errors:
        sys.exit("\n".join(errors))
    if args.command == "check":
        print(f"release {read_version(root)} ok")
    elif args.command == "build":
        assets, notes = build(root, args.out)
        print("\n".join(str(p) for p in [*assets, notes]))
    else:
        publish(root)


if __name__ == "__main__":
    main()
