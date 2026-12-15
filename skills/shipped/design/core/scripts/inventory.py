#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Design inventory: what a project already has, read before anything is drawn.

Walks a project (skipping node_modules, .git, build output) and writes inventory.toon with:
  stack        UI, styling, icon, font and dialog/toast libraries from every package.json and
               requirements/pyproject file
  config       design config files: tailwind / postcss / theme / tokens / variables / storybook /
               shadcn components.json / bootstrap overrides
  tokens       files defining CSS custom properties or SCSS variables, with counts and a sample
  fonts        font families declared and @font-face blocks
  components   component folders (components, ui, shared, common, widgets, design-system) and
               their files
  wrappers     files whose folder or name carries a --pattern term, shared/common/utils first:
               the project's own way of doing that thing (its wrapper, hook or component)
  styles       style files for the pattern (a plugin theme, an override)
  sites        files that use the pattern most, tests left out

Pick --pattern from the stack: the library's own names (swal,sweetalert for sweetalert2; toast for
react-toastify) beat a generic word like "modal".

A build starts from this file: reuse what it lists, and report what it lacks as a gap.

Run:
  uv run --script inventory.py <project-root> --pattern alert,swal,modal,toast [--out <dir>]
  uv run --script inventory.py --selftest
Exit 1 when the root does not exist. Writes <out>/inventory.toon (default: ./design-inventory).
"""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", "dist", "build", "out", ".next", ".nuxt", ".turbo", ".cache",
             "coverage", "vendor", "__pycache__", ".venv", "venv", "target", ".svelte-kit", "storybook-static"}
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".html", ".css", ".scss", ".sass",
            ".less", ".py", ".dart", ".swift", ".kt", ".cshtml", ".razor", ".php", ".erb", ".luau", ".lua"}
STYLE_EXT = {".css", ".scss", ".sass", ".less"}
TOKEN_WORDS = {"ui", "css", "mui", "ds", "less", "sass", "emotion", "styled", "motion", "toast"}
UI_WORDS = ("icon", "font", "theme", "style", "css", "tailwind", "bootstrap", "antd", "mui",
            "chakra", "mantine", "radix", "shadcn", "headless", "prime", "element", "vuetify", "quasar",
            "swal", "sweetalert", "toast", "notif", "modal", "dialog", "alert", "chart", "motion",
            "framer", "animate", "material", "fluent", "carbon", "daisy", "flowbite", "heroicons",
            "lucide", "fontawesome", "sonner", "postcss", "toastify", "iconify")
SHARED_DIRS = {"shared", "common", "utils", "util", "lib", "hooks", "helpers", "core", "plugins", "providers",
               "services", "design-system", "ui"}
TEST_PATH = re.compile(r"(^|/)(e2e|tests?|__tests__|spec|cypress|playwright|stories)(/|$)|\.(test|spec|pw|stories)\.", re.I)
CONFIG_NAMES = re.compile(
    r"^(tailwind\.config\.\w+|postcss\.config\.\w+|components\.json|theme\.\w+|tokens?\.\w+|.*\.tokens\.json|"
    r"_?variables\.(s?css|less|sass)|_?theme\.(s?css|less|sass)|_?custom\.(s?css|sass)|design-tokens\.\w+|"
    r"styles?\.config\.\w+|uno\.config\.\w+|panda\.config\.\w+|stitches\.config\.\w+|vuetify\.\w+|"
    r"main\.(js|ts|cjs|mjs)|preview\.(js|ts|tsx|jsx))$", re.I)
COMPONENT_DIRS = {"components", "ui", "shared", "common", "widgets", "design-system", "ds", "atoms",
                  "molecules", "organisms", "elements", "primitives"}
CSS_VAR = re.compile(r"(?<![\w-])(--[\w-]+)\s*:")
SCSS_VAR = re.compile(r"^\s*(\$[\w-]+)\s*:", re.M)
FONT_FAMILY = re.compile(r"font-family\s*:\s*([^;}{]+)", re.I)
FONT_FACE = re.compile(r"@font-face", re.I)
MAX_FILE = 512 * 1024
MAX_SITES = 25


def walk(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and (d == ".storybook" or not d.startswith(".")))
        for name in sorted(filenames):
            yield Path(dirpath) / name


def read(path):
    try:
        if path.stat().st_size > MAX_FILE:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def is_ui_dep(name):
    low = name.lower()
    return bool(set(re.split(r"[@/\-_.]", low)) & TOKEN_WORDS) or any(w in low for w in UI_WORDS)


def deps_from(path, text):
    if path.name == "package.json":
        try:
            data = json.loads(text)
        except ValueError:
            return []
        found = []
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            for name, version in (data.get(key) or {}).items():
                if is_ui_dep(name):
                    found.append((name, str(version)))
        return found
    if path.name.startswith("requirements") and path.suffix == ".txt" or path.name == "pyproject.toml":
        found = []
        for line in text.splitlines():
            m = re.match(r'\s*"?([A-Za-z0-9_.\-]+)\s*([<>=~!]=?[^",;\s]*)?', line)
            if m and is_ui_dep(m.group(1)) and not line.strip().startswith(("#", "[")):
                found.append((m.group(1), m.group(2) or ""))
        return found
    return []


def pattern_regex(terms):
    return re.compile("|".join(re.escape(t) for t in terms), re.I) if terms else None


def scan(root, terms):
    root = Path(root).resolve()
    result = {"stack": [], "config": [], "tokens": [], "fonts": {}, "font_faces": 0, "components": {},
              "wrappers": [], "styles": [], "hits": {}, "site_total": 0, "storybook": False}
    rx = pattern_regex(terms)
    for path in walk(root):
        rel = path.relative_to(root).as_posix()
        if ".storybook" in rel:
            result["storybook"] = True
        text = None
        if path.name in ("package.json", "pyproject.toml") or path.name.startswith("requirements"):
            text = read(path)
            for name, version in deps_from(path, text):
                result["stack"].append((name, version, rel))
        if CONFIG_NAMES.match(path.name) and (path.name not in ("main.js", "main.ts", "main.cjs", "main.mjs",
                                                                "preview.js", "preview.ts", "preview.tsx",
                                                                "preview.jsx") or ".storybook" in rel):
            result["config"].append(rel)
        if path.suffix.lower() not in CODE_EXT:
            continue
        if text is None:
            text = read(path)
        if path.suffix.lower() in STYLE_EXT or path.suffix.lower() in {".vue", ".svelte", ".html"}:
            css_vars = sorted(set(CSS_VAR.findall(text)))
            scss_vars = sorted(set(SCSS_VAR.findall(text))) if path.suffix.lower() in {".scss", ".sass"} else []
            if css_vars or scss_vars:
                names = css_vars + scss_vars
                result["tokens"].append((rel, len(css_vars), len(scss_vars), " ".join(names[:8])))
            for fam in FONT_FAMILY.findall(text):
                fam = re.sub(r"['\"]", "", fam).strip()
                if fam and fam not in ("null", "inherit", "initial") and not fam.startswith(("var(", "$")):
                    result["fonts"][fam] = result["fonts"].get(fam, 0) + 1
            result["font_faces"] += len(FONT_FACE.findall(text))
        dirs = Path(rel).parts[:-1]
        cut = next((i for i, d in enumerate(dirs) if d in COMPONENT_DIRS), None)
        if cut is not None:
            result["components"].setdefault("/".join(dirs[:cut + 1]), []).append(path.stem)
        if rx and not TEST_PATH.search(rel):
            hits = sum(1 for line in text.splitlines() if rx.search(line))
            if hits:
                result["hits"][rel] = hits
                result["site_total"] += hits
            if rx.search("/".join(Path(rel).parts[-3:-1]) + "/" + path.stem):
                bucket = "styles" if path.suffix.lower() in STYLE_EXT else "wrappers"
                result[bucket].append(rel)
    return result


def q(value):
    value = str(value)
    if value == "" or re.search(r'[,:"\n]|^\s|\s$', value):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'
    return value


def table(name, fields, rows):
    lines = [f"{name}[{len(rows)}]{{{','.join(fields)}}}:"]
    lines += ["  " + ",".join(q(c) for c in row) for row in rows]
    return lines


def to_toon(root, terms, r):
    lines = [f"root: {q(root)}", f"pattern: {q(','.join(terms))}", f"storybook: {str(r['storybook']).lower()}"]
    lines += table("stack", ["package", "version", "file"], r["stack"])
    lines += table("config", ["file"], [(c,) for c in r["config"]])
    tokens = sorted(r["tokens"], key=lambda t: -(t[1] + t[2]))[:30]
    lines += table("tokens", ["file", "css_vars", "scss_vars", "sample"], tokens)
    fonts = sorted(r["fonts"].items(), key=lambda f: -f[1])[:15]
    lines += table("fonts", ["family", "uses"], fonts)
    lines.append(f"font_faces: {r['font_faces']}")
    comps = sorted(r["components"].items(), key=lambda c: -len(c[1]))[:20]
    lines += table("components", ["dir", "count", "sample"],
                   [(d, len(f), " ".join(sorted(set(f))[:12])) for d, f in comps])
    def shared_first(rel):
        return (not set(Path(rel).parts[:-1]) & SHARED_DIRS, -r["hits"].get(rel, 0), rel)
    wrappers = sorted(r["wrappers"], key=shared_first)[:20]
    lines += table("wrappers", ["file", "hits"], [(w, r["hits"].get(w, 0)) for w in wrappers])
    lines += table("styles", ["file"], [(f,) for f in sorted(r["styles"])[:20]])
    lines.append(f"site_total: {r['site_total']}")
    top = sorted(r["hits"].items(), key=lambda h: -h[1])[:MAX_SITES]
    lines += table("sites", ["file", "hits"], top)
    gaps = []
    if not r["config"] and not r["tokens"]:
        gaps.append("no design config or tokens found: say so and ask before inventing a palette")
    if terms and not r["wrappers"] and not r["site_total"]:
        gaps.append("pattern not used yet: build it from the stack's own component, not a new look")
    lines += table("gaps", ["note"], [(g,) for g in gaps])
    return "\n".join(lines) + "\n"


def selftest():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "node_modules" / "x").mkdir(parents=True)
        (root / "node_modules" / "x" / "alert.js").write_text("Swal.fire()", encoding="utf-8")
        (root / "package.json").write_text(json.dumps({"dependencies": {"sweetalert2": "^11", "bootstrap": "^5", "lodash": "4", "electron-builder": "26"}}), encoding="utf-8")
        (root / "e2e").mkdir()
        (root / "e2e" / "alert.pw.ts").write_text("Swal.fire()", encoding="utf-8")
        (root / "src" / "scss" / "plugins").mkdir(parents=True)
        (root / "src" / "scss" / "plugins" / "_sweetalert2.scss").write_text(".swal2-popup { border-radius: 8px; }", encoding="utf-8")
        (root / "src" / "features").mkdir(parents=True)
        (root / "src" / "features" / "ImportAlert.tsx").write_text("Swal.fire()", encoding="utf-8")
        (root / "src" / "components").mkdir(parents=True)
        (root / "src" / "components" / "AppAlert.tsx").write_text("export const show = () => Swal.fire({icon: 'error'})\n", encoding="utf-8")
        (root / ".storybook").mkdir()
        (root / ".storybook" / "preview.ts").write_text("export default {}", encoding="utf-8")
        (root / "src" / "page.tsx").write_text("import {show} from './components/AppAlert'\nshow()\n", encoding="utf-8")
        (root / "src" / "_variables.scss").write_text("$primary: #123;\n:root { --brand: #fff; --gap: 4px; }\nbody { font-family: 'Sarabun', sans-serif; }\n", encoding="utf-8")
        r = scan(root, ["alert", "swal"])
        toon = to_toon(str(root), ["alert", "swal"], r)
        names = [s[0] for s in r["stack"]]
        assert names == ["sweetalert2", "bootstrap"], names
        assert r["config"] == [".storybook/preview.ts", "src/_variables.scss"], r["config"]
        assert r["storybook"]
        assert r["tokens"][0][:3] == ("src/_variables.scss", 2, 1), r["tokens"]
        assert "Sarabun, sans-serif" in r["fonts"], r["fonts"]
        assert sorted(r["wrappers"]) == ["src/components/AppAlert.tsx", "src/features/ImportAlert.tsx"], r["wrappers"]
        assert r["styles"] == ["src/scss/plugins/_sweetalert2.scss"], r["styles"]
        assert "e2e/alert.pw.ts" not in r["hits"], r["hits"]
        assert toon.index("src/components/AppAlert.tsx,1") < toon.index("src/features/ImportAlert.tsx"), toon
        assert "src/components" in r["components"], r["components"]
        assert "stack[2]{package,version,file}:" in toon and "gaps[0]" in toon, toon
        empty = Path(d) / "empty"
        empty.mkdir()
        assert "no design config" in to_toon(str(empty), ["alert"], scan(empty, ["alert"]))
    print("selftest ok")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root")
    ap.add_argument("--pattern", default="", help="comma-separated terms for the thing being designed")
    ap.add_argument("--out", default="design-inventory")
    args = ap.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"no such project: {root}", file=sys.stderr)
        return 1
    terms = [t.strip() for t in args.pattern.split(",") if t.strip()]
    toon = to_toon(str(root.resolve()), terms, scan(root, terms))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "inventory.toon").write_text(toon, encoding="utf-8")
    print(out / "inventory.toon")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
