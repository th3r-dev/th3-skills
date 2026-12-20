# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check that every language's messages match the base language's.

  check_locales.py <folder> [--langs en,th] [--same 'brand.*' ...]
  check_locales.py --selftest

<folder> holds <lang>.json, or <lang>/*.json where the file name becomes the first part of the key. Nested
objects become dotted keys. The first language is the base. Findings, one per line, exit 1 on any:

  missing       the base has the key, this language doesn't
  extra         this language has a key the base lacks
  empty         the message is blank
  placeholders  the {names}, {{names}}, %s or <tags> differ from the base's
  untranslated  the message equals the base's (allow a brand name or a code with --same <key pattern>)
  script        Thai letters in a message that is not Thai
"""
import argparse
import fnmatch
import json
import re
import sys
import tempfile
from pathlib import Path

THAI = re.compile(r"[\u0e00-\u0e7f]")
LETTER = re.compile(r"[^\W\d_]")
PRINTF = re.compile(r"%(?:\(\w+\))?[sdif]")
TAG = re.compile(r"</?([A-Za-z][\w-]*)[^>]*>")
DOUBLE = re.compile(r"\{\{\s*([\w.]+)[^}]*\}\}")


def flatten(value, prefix=""):
    if isinstance(value, dict):
        return {k: v for name, child in value.items()
                for k, v in flatten(child, f"{prefix}.{name}" if prefix else name).items()}
    if isinstance(value, list):
        return flatten({str(i): child for i, child in enumerate(value)}, prefix)
    return {prefix: "" if value is None else str(value)}


def messages(folder, lang):
    single, many = folder / f"{lang}.json", folder / lang
    if single.is_file():
        return flatten(json.loads(single.read_text(encoding="utf-8")))
    files = sorted(many.glob("*.json"))
    if not files:
        raise SystemExit(f"no {single} and no {many}/*.json")
    return {k: v for f in files for k, v in flatten(json.loads(f.read_text(encoding="utf-8")), f.stem).items()}


def closing(text, start):
    """The index of the brace that closes the one at `start`, or the end of an unclosed message."""
    depth = 0
    for i in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return i
    return len(text)


def names(text):
    """The argument names of an ICU message, branches of a plural or select included."""
    found, i = set(), 0
    while (i := text.find("{", i)) != -1:
        end = closing(text, i)
        name, *rest = text[i + 1:end].split(",", 2)
        if re.fullmatch(r"\s*[\w.]+\s*", name):
            found.add(name.strip())
        if len(rest) == 2 and rest[0].strip() in ("plural", "select", "selectordinal"):
            branches, j = rest[1], 0
            while (j := branches.find("{", j)) != -1:
                stop = closing(branches, j)
                found |= names(branches[j + 1:stop])
                j = stop + 1
        i = end + 1
    return found


def placeholders(text):
    single = DOUBLE.sub("", text)
    return (sorted(set(DOUBLE.findall(text)) | names(single)), sorted(PRINTF.findall(single)), sorted(TAG.findall(single)))


def compare(base, other, lang, same=()):
    allowed = lambda key: any(fnmatch.fnmatchcase(key, p) for p in same)
    for key in sorted(base.keys() | other.keys()):
        if key not in other:
            yield "missing", lang, key, base[key]
        elif key not in base:
            yield "extra", lang, key, other[key]
        elif not other[key].strip():
            yield "empty", lang, key, base[key]
        elif placeholders(base[key]) != placeholders(other[key]):
            yield "placeholders", lang, key, other[key]
        elif other[key] == base[key] and LETTER.search(base[key]) and not allowed(key):
            yield "untranslated", lang, key, other[key]


def check(folder, langs, same=()):
    catalogs = {lang: messages(Path(folder), lang) for lang in langs}
    base = catalogs[langs[0]]
    found = [("empty", langs[0], k, "") for k, v in base.items() if not v.strip()]
    found += [("script", lang, k, v) for lang, c in catalogs.items() if not lang.startswith("th")
              for k, v in c.items() if THAI.search(v) and not any(fnmatch.fnmatchcase(k, p) for p in same)]
    for lang in langs[1:]:
        found += compare(base, catalogs[lang], lang, same)
    return found, len(base)


def selftest():
    en = {"nav": {"home": "Home", "lang": "ไทย"}, "brand": "Acme", "due": "Due {date}", "n": "{count, plural, one {# task} other {tasks}}",
          "hi": "Hello {{name}}", "link": "Read <a>this</a>", "gone": "Gone", "blank": "Blank", "left": "Left as is", "num": "404"}
    th = {"nav": {"home": "หน้าแรก", "lang": "ไทย"}, "brand": "Acme", "due": "ครบกำหนด {day}", "n": "{count, plural, other {# งาน}}",
          "hi": "สวัสดี {{name}}", "link": "อ่าน<a>ตรงนี้</a>", "blank": " ", "left": "Left as is", "num": "404", "new": "ใหม่"}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for lang, data in (("en", en), ("th", th)):
            (folder / f"{lang}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        found, count = check(folder, ["en", "th"], ["brand", "nav.lang"])
        assert {(kind, key) for kind, _, key, _ in found} == {
            ("missing", "gone"), ("extra", "new"), ("empty", "blank"), ("placeholders", "due"), ("untranslated", "left")}, found
        assert count == 11, count
        assert ("script", "en", "nav.lang", "ไทย") in check(folder, ["en", "th"])[0]
        for lang in ("en", "th"):
            (folder / "split" / lang).mkdir(parents=True)
            (folder / "split" / lang / "board.json").write_text('{"add": "%s"}' % {"en": "Add", "th": "เพิ่ม"}[lang], encoding="utf-8")
        assert messages(folder / "split", "th") == {"board.add": "เพิ่ม"} and check(folder / "split", ["en", "th"]) == ([], 1)
    assert names("{g, select, a {{who} x} other {{who} y}} {n}") == {"g", "who", "n"}
    print("selftest ok")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--langs", default="en,th", help="base language first (default en,th)")
    parser.add_argument("--same", action="append", default=[], metavar="KEY", help="key pattern that may be equal in every language")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        selftest()
        return 0
    if not args.folder:
        parser.error("give the folder that holds the catalogs, or --selftest")
    langs = args.langs.split(",")
    found, count = check(args.folder, langs, args.same)
    for kind, lang, key, text in found:
        print(f"{kind:<13} {lang}  {key}  {text[:70]!r}")
    print(f"{count} messages, {', '.join(langs)}: {'ok' if not found else f'{len(found)} findings'}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
