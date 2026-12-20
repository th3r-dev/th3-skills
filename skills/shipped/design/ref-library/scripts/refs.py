# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Fetch design references on demand, pinned and checked: a brand's DESIGN.md, or the taste-skill kit.

  refs.py list [word ...]              brands whose name, group or look has every word (offline)
  refs.py get <slug> [...] [--out refs] write <out>/<slug>.DESIGN.md for each brand
  refs.py taste                        unpack taste-skill 2.6.0 into the cache and print its folder
  refs.py --selftest                   offline

The brands come from VoltAgent/awesome-design-md at the commit in library.toon, each file checked against its
git blob id. taste-skill is the release ZIP of Leonxlnx/taste-skill, checked against its SHA-256. Both are MIT
and stay out of the repo: --out must sit under the current folder, and the kit goes to the user cache.
"""
import argparse
import csv
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

LIBRARY = Path(__file__).resolve().parents[1] / "library.toon"
TASTE_URL = "https://github.com/Leonxlnx/taste-skill/releases/download/v2.6.0/design-taste-frontend-2.6.0.zip"
TASTE_SHA256 = "9b7262eb51a2d6c08e924ccf037743f3dc72870dd9405ddf4d73c56a29e67c02"
TASTE_FOLDER = "design-taste-frontend"
MAX_BYTES = 20 * 1024 * 1024


def library(path=LIBRARY):
    """The catalogue: its repo, its commit and one row per brand."""
    head, table = path.read_text(encoding="utf-8").split("brands[", 1)
    meta = dict(line.split(": ", 1) for line in head.splitlines())
    title, body = table.split("\n", 1)
    count, columns = re.fullmatch(r"(\d+)\]\{(.+)\}:", title).groups()
    rows = [dict(zip(columns.split(","), row)) for row in csv.reader(body.splitlines(), skipinitialspace=True)]
    assert len(rows) == int(count), f"library.toon declares {count} brands and has {len(rows)}"
    return meta, rows


def matching(rows, words):
    text = lambda r: " ".join((r["slug"], r["name"], r["group"], r["look"])).lower()
    return [r for r in rows if all(w.lower() in text(r) for w in words)]


def picked(rows, slugs):
    by_slug = {r["slug"]: r for r in rows}
    unknown = [s for s in slugs if s not in by_slug]
    if unknown:
        raise SystemExit(f"not in the library: {', '.join(unknown)}. See: refs.py list <word>")
    return [by_slug[s] for s in dict.fromkeys(slugs)]


def download(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError) as error:
        raise SystemExit(f"could not fetch {url}: {error}. Work from core/references/taste.md instead") from None
    if len(data) > MAX_BYTES:
        raise SystemExit(f"{url} is over {MAX_BYTES} bytes")
    return data


def blob_id(data):
    """The id git gives a file with this content."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def checked(what, got, want):
    if got != want:
        raise SystemExit(f"{what}: checksum {got} is not the pinned {want}. Nothing was written")


def inside_cwd(path):
    base, full = Path.cwd().resolve(), Path(path).resolve()
    if full != base and base not in full.parents:
        raise SystemExit(f"--out {path}: outside the current folder ({base})")
    return full


def get(slugs, out, fetch=download):
    meta, rows = library()
    folder = inside_cwd(out)
    files = []
    for brand in picked(rows, slugs):
        data = fetch(f"https://raw.githubusercontent.com/{meta['repo']}/{meta['commit']}/design-md/{brand['slug']}/DESIGN.md")
        checked(brand["slug"], blob_id(data), brand["blob"])
        files.append((folder / f"{brand['slug']}.DESIGN.md", data))
    folder.mkdir(parents=True, exist_ok=True)
    for target, data in files:
        target.write_bytes(data)
    return [target for target, _ in files]


def unpack(data, folder):
    """Extract the kit into `folder`, refusing any entry that would land outside it."""
    with zipfile.ZipFile(io.BytesIO(data)) as kit:
        for name in kit.namelist():
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or path.parts[0] != TASTE_FOLDER:
                raise SystemExit(f"unexpected path in the kit: {name}")
        if sum(item.file_size for item in kit.infolist()) > MAX_BYTES:
            raise SystemExit("the kit unpacks to more than expected")
        kit.extractall(folder)


def cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "th3-skills" / f"taste-skill-{TASTE_SHA256[:12]}"


def taste(cache=None, fetch=download):
    cache = cache or cache_dir()
    if not cache.exists():
        data = fetch(TASTE_URL)
        checked("taste-skill", hashlib.sha256(data).hexdigest(), TASTE_SHA256)
        cache.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
            unpack(data, tmp)
            shutil.move(tmp + "/" + TASTE_FOLDER, cache)
    return cache


def refused(call):
    try:
        call()
    except SystemExit:
        return True
    return False


def selftest():
    meta, rows = library()
    assert re.fullmatch(r"[0-9a-f]{40}", meta["commit"]) and meta["license"] == "MIT"
    assert all(re.fullmatch(r"[a-z0-9.\-]+", r["slug"]) and re.fullmatch(r"[0-9a-f]{40}", r["blob"]) for r in rows)
    assert len({r["slug"] for r in rows}) == len(rows)
    assert "linear.app" in [r["slug"] for r in matching(rows, ["PRODUCTIVITY", "purple"])]
    assert refused(lambda: picked(rows, ["no-such-brand"])) and len(picked(rows, ["stripe", "stripe"])) == 1
    assert blob_id(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a", "the id git hash-object gives"
    assert refused(lambda: inside_cwd("/etc"))
    assert refused(lambda: get(["stripe"], "refs-selftest", fetch=lambda url: b"changed"))
    assert not Path("refs-selftest").exists(), "a failed check writes nothing"
    with tempfile.TemporaryDirectory() as tmp:
        assert refused(lambda: taste(Path(tmp) / "kit", fetch=lambda url: b"changed")) and not os.listdir(tmp)
        for name in ("../evil", "/evil", "other/file"):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as kit:
                kit.writestr(name, "x")
            assert refused(lambda data=data: unpack(data.getvalue(), tmp)), name
    print("selftest ok")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--selftest", action="store_true")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("list").add_argument("words", nargs="*")
    fetch = commands.add_parser("get")
    fetch.add_argument("slugs", nargs="+")
    fetch.add_argument("--out", default="refs")
    commands.add_parser("taste")
    args = parser.parse_args()
    if args.selftest:
        selftest()
    elif args.command == "list":
        for r in matching(library()[1], args.words):
            print(f"{r['slug']:<16} {r['group']:<30} {r['look']}")
    elif args.command == "get":
        for path in get(args.slugs, args.out):
            print(path)
    elif args.command == "taste":
        print(taste())
    else:
        parser.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
