"""Package and publish a version of the skills. Run from the repo root.

    uv run --no-project python scripts/release.py check             # versions agree, CHANGELOG.md has the section
    uv run --no-project python scripts/release.py build             # dist/: one zip per shipped skill, checksums, notes
    uv run --no-project python scripts/release.py --selftest

The version lives in .claude-plugin/plugin.json and marketplace.json. The
release workflow publishes dist/ when that version has no release yet.
"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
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


def title(root, version):
    """The words after the colon in '## <version> (<date>): <title>'."""
    path = root / CHANGELOG
    text = path.read_text() if path.exists() else ""
    found = re.search(rf"^## {re.escape(version)} \(\d{{4}}-\d\d-\d\d\): (\S.*)$", text, re.MULTILINE)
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
    if not title(root, version):
        errors.append(f"{CHANGELOG} heading must read '## {version} (YYYY-MM-DD): short title'")
    return errors


def build(root):
    """Write dist/: a zip per shipped skill from the committed files, checksums, notes, the tag name and the title."""
    dist = root / "dist"
    if dist.exists():
        sys.exit("dist/ already exists; move it away first")
    dist.mkdir()
    archive = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD", "skills/shipped"], cwd=root, check=True, capture_output=True,
    ).stdout
    skills = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            if member.isfile():
                name, inner = Path(member.name).parts[2], Path(*Path(member.name).parts[2:])
                skills.setdefault(name, []).append((inner.as_posix(), member.mode, tar.extractfile(member).read()))
    sums = []
    for name, files in sorted(skills.items()):
        target = dist / f"{name}.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zipped:
            for inner, mode, data in files:
                info = zipfile.ZipInfo(inner)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o100000 | mode) << 16
                zipped.writestr(info, data)
        sums.append(f"{hashlib.sha256(target.read_bytes()).hexdigest()}  {target.name}\n")
    (dist / "SHA256SUMS").write_text("".join(sums))
    version = read_version(root)
    (dist / "tag").write_text(f"v{version}\n")
    (dist / "title").write_text(f"v{version}: {title(root, version)}\n")
    (dist / "notes.md").write_text(f"""{section(root, version)}

## Install this version

Already have the plugin? Run `/plugin marketplace remove th3-skills` first, or it stays on the version you have.

```
/plugin marketplace add th3r-dev/th3-skills@v{version}
/plugin install th3-skills@th3-skills
```

One skill: `npx skills@latest add 'th3r-dev/th3-skills#v{version}' --skill plans`

Each zip below holds one skill. Hooks, and links from one skill to another, work only in the full plugin.
""")
    return sorted(p.name for p in dist.iterdir())


def selftest():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        skill = root / "skills/shipped/alpha"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("# alpha\n")
        (root / ".claude-plugin").mkdir()
        (root / PLUGIN).write_text(json.dumps({"version": "1.10.0", "skills": ["./skills/shipped/alpha"]}))
        (root / MARKETPLACE).write_text(json.dumps({"plugins": [{"version": "1.10.0"}]}))
        (root / CHANGELOG).write_text("# Changelog\n\n## 1.10.0 (2026-01-02): new things\n\n- new\n\n## 1.1.0\n\n- old\n")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run([*git, "add", "-A"], cwd=root, check=True)
        subprocess.run([*git, "commit", "-qm", "x"], cwd=root, check=True)
        (skill / "untracked.txt").write_text("never ships")
        assert check(root) == []
        assert section(root, "1.10.0") == "- new"
        assert section(root, "1.1.0") == "- old"
        assert build(root) == ["SHA256SUMS", "alpha.zip", "notes.md", "tag", "title"]
        with zipfile.ZipFile(root / "dist/alpha.zip") as zipped:
            assert zipped.namelist() == ["alpha/SKILL.md"]
            assert zipped.read("alpha/SKILL.md") == b"# alpha\n"
        notes = (root / "dist/notes.md").read_text()
        assert "- new" in notes and "- old" not in notes
        assert (root / "dist/tag").read_text() == "v1.10.0\n"
        assert (root / "dist/title").read_text() == "v1.10.0: new things\n"
        (root / MARKETPLACE).write_text(json.dumps({"plugins": [{"version": "1.9.0"}]}))
        (root / CHANGELOG).write_text("# Changelog\n\n## 1.10.0\n\n## 1.1.0\n\n- old\n")
        assert len(check(root)) == 3, check(root)
    print("selftest ok")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=("check", "build"))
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
    else:
        print("\n".join(build(root)))


if __name__ == "__main__":
    main()
