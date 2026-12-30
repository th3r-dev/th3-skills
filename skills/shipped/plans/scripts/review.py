#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Open a report page for the user, collect their answers on it, and print them for the agent.

  review.py <page.html> [--timeout MINUTES] [--no-open]
  review.py --selftest

Mark each question in the page: <dd data-ask="id" data-options="Recommended|Other">. Without data-options the user
types the answer. The page is served on 127.0.0.1 under a one-time address, with the files beside and below it, all
read once when the command starts; it gets the answer fields added and the file on disk is not changed. The questions are numbered, with
Previous, Next, a button for each and one that jumps to those not answered. The user picks, adds notes and presses
Approve (every question answered) or Ask for changes. The answers are printed and saved beside the page as
<page>.answers.toon; the file from an earlier round is deleted when the command starts. A page with a
Content-Security-Policy <meta>, a <base href> or a data-ask inside <template> is refused, since the answer fields can't
work on it.

The page counts down to the timeout. It closes its tab after the answers are sent, and at zero if nothing was entered.
review.toon sets both, in the page's folder or up to three folders above it; the nearest wins:

  minutes: 120
  close: true

Exit 0 answered, 2 bad page, settings or usage, 3 no answer before the timeout.
"""
from __future__ import annotations

import argparse
import contextlib
import http.client
import io
import json
import mimetypes
import re
import secrets
import sys
import tempfile
import threading
import time
import webbrowser
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

VERDICTS = ("approved", "changes")
SETTINGS_FILE = "review.toon"
NOT_AN_ANSWER = "not an answer to this page"
DEFAULTS = {"minutes": 120.0, "close": True}
LIMIT = 200_000
FOLDER_LIMIT = 100_000_000
NUMBER = re.compile(r"-?\d+(\.\d+)?([eE][+-]?\d+)?")
STYLE = """
.rv-box{margin:12px 0 0;padding:10px 12px;border:2px dashed #b45309;border-radius:10px;background:#fff;color:#111;
font:15px/1.4 system-ui,sans-serif;text-align:left;min-width:0}
.rv-box.rv-done{border:2px solid #2f5bea}
.rv-box.rv-here{box-shadow:0 0 0 4px #11111133}
.rv-legend{padding:0 4px;font-weight:700;color:#b45309}
.rv-done .rv-legend{color:#2f5bea}
.rv-option{display:block;padding:6px 0;cursor:pointer}
.rv-option b{margin-left:8px;font-size:12px;color:#2f5bea}
.rv-text{box-sizing:border-box;width:100%;margin-top:6px;padding:8px;border:1px solid #999;border-radius:6px;
font:inherit;background:#fff;color:#111}
.rv-bar{position:fixed;left:0;right:0;bottom:0;z-index:2147483647;box-sizing:border-box;max-height:60vh;overflow:auto;
display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:12px 16px;background:#fff;color:#111;
border-top:1px solid #999;box-shadow:0 -4px 16px #0003;font:15px/1.4 system-ui,sans-serif}
.rv-bar .rv-text{flex:1 1 240px;width:auto;margin:0}
.rv-nav{display:flex;flex-wrap:wrap;flex-basis:100%;gap:8px;align-items:center}
.rv-dots{display:flex;flex-wrap:wrap;gap:4px}
.rv-count{font-weight:700}
.rv-clock{margin-left:auto;font-variant-numeric:tabular-nums}
.rv-clock.rv-soon{font-weight:700;color:#b45309}
.rv-status{flex-basis:100%;font-weight:700;color:#b91c1c}
.rv-status:empty{display:none}
.rv-actions{display:flex;flex-wrap:wrap;gap:8px}
.rv-bar button{min-height:44px;padding:0 16px;border:1px solid #2f5bea;border-radius:8px;background:#fff;
color:#2f5bea;font:inherit;font-weight:700;cursor:pointer}
.rv-bar .rv-primary{background:#2f5bea;color:#fff}
.rv-bar button:disabled{opacity:.4;cursor:default}
.rv-bar .rv-dot{min-width:34px;min-height:34px;padding:0;border:2px dashed #b45309;border-radius:17px;color:#b45309}
.rv-bar .rv-dot.rv-done{border:2px solid #2f5bea;background:#2f5bea;color:#fff}
.rv-bar .rv-dot[aria-current]{outline:3px solid #111;outline-offset:1px}
.rv-bar .rv-count:disabled{opacity:1;border-color:transparent;color:#111}
.rv-prev::before,.rv-next::after{content:"";display:inline-block;width:7px;height:7px;border:solid currentColor;
border-width:2px 2px 0 0}
.rv-prev::before{margin-right:8px;transform:rotate(-135deg)}
.rv-next::after{margin-left:8px;transform:rotate(45deg)}
@media (max-width:600px){.rv-bar{gap:8px;padding:8px 12px}.rv-dots{order:1}.rv-clock{order:2}.rv-wide{display:none}}
"""
SCRIPT = """
((settings) => {
  const make = (tag, props = {}, ...children) => {
    const node = document.createElement(tag);
    Object.entries(props).forEach(([key, value]) => {
      if (key === "role" || key.startsWith("aria-")) node.setAttribute(key, value);
      else node[key] = value;
    });
    node.append(...children);
    return node;
  };
  const button = (textContent, className, onclick) => make("button", { type: "button", textContent, className, onclick });
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fields = [...document.querySelectorAll("[data-ask]")].map((ask) => {
    const id = ask.dataset.ask.trim();
    const options = (ask.dataset.options || "").split("|").map((o) => o.trim()).filter(Boolean);
    const legend = make("legend", { className: "rv-legend" });
    const box = make("fieldset", { className: "rv-box" }, legend);
    const radios = options.map((value, i) => {
      const input = make("input", { type: "radio", name: "rv-" + id, value });
      box.append(make("label", { className: "rv-option" }, input, " " + value, ...(i ? [] : [make("b", { textContent: "recommended" })])));
      return input;
    });
    const typed = options.length ? null : make("textarea", { className: "rv-text", rows: 2, "aria-label": "Answer for " + id });
    const note = options.length ? make("input", { className: "rv-text", placeholder: "Note (optional)", "aria-label": "Note for " + id }) : null;
    box.append(typed || note);
    (ask.tagName === "TR" ? ask.lastElementChild : ask).append(box);
    return {
      id, ask, box, legend, radios,
      input: () => radios.find((r) => r.checked) || radios[0] || typed,
      choice: () => (typed ? typed.value.trim() : (radios.find((r) => r.checked) || { value: "" }).value),
      note: () => (note ? note.value.trim() : ""),
    };
  });
  const total = fields.length;
  let at = -1;
  let jumped = 0;
  let dirty = false;
  let done = false;
  let misses = 0;
  const left = () => fields.map((_, k) => (at + 1 + k) % total).filter((k) => !fields[k].choice());
  const go = (i) => {
    at = (i + total) % total;
    jumped = Date.now();
    const { ask, box, input } = fields[at];
    for (let d = ask.closest("details"); d; d = d.parentElement.closest("details")) d.open = true;
    const whole = ask.offsetHeight > 0 && ask.offsetHeight < innerHeight - bar.offsetHeight - 32;
    const target = whole ? ask : box;
    target.style.scrollMarginBottom = bar.offsetHeight + (whole ? 0 : 16) + "px";
    target.scrollIntoView({ block: whole ? "center" : "end", behavior: calm ? "auto" : "smooth" });
    input().focus({ preventScroll: true });
    refresh();
  };
  const step = (by) => {
    const here = at >= 0 && fields[at].box.getBoundingClientRect();
    if (here && (Date.now() - jumped < 1000 || (here.bottom > 0 && here.top < innerHeight - bar.offsetHeight))) {
      go(at + by);
      return;
    }
    const first = fields.findIndex((f) => f.box.getBoundingClientRect().bottom > 0);
    const from = first < 0 ? total : first;
    go(by > 0 ? from : from - 1);
  };
  const dots = fields.map((_, i) => button(String(i + 1), "rv-dot", () => go(i)));
  const previous = button("Previous", "rv-prev", () => step(-1));
  const next = button("Next", "rv-next", () => step(1));
  const count = button("", "rv-count", () => go(left()[0]));
  const clock = make("span", { className: "rv-clock", role: "timer" });
  const status = make("span", { className: "rv-status", "aria-live": "polite" });
  const comment = make("textarea", { className: "rv-text", rows: 1, placeholder: "Anything else to change?", "aria-label": "Anything else to change" });
  const accept = button("Accept recommended", "", () => {
    fields.filter((f) => f.radios.length && !f.choice()).forEach((f) => { f.radios[0].checked = true; });
    dirty = true;
    refresh();
  });
  const changes = button("Ask for changes", "", () => send("changes"));
  const approve = button("Approve", "rv-primary", () => send("approved"));
  const nav = make("div", { className: "rv-nav" }, previous, make("div", { className: "rv-dots" }, ...dots), next, count, clock);
  const bar = make("div", { className: "rv-bar" }, nav, comment, make("div", { className: "rv-actions" }, accept, changes, approve), status);
  document.body.append(bar);
  const refresh = () => {
    const open = left().length;
    fields.forEach((f, i) => {
      const answered = Boolean(f.choice());
      const state = answered ? "answered" : "not answered";
      f.box.classList.toggle("rv-done", answered);
      f.box.classList.toggle("rv-here", i === at);
      f.legend.textContent = "Question " + (i + 1) + " of " + total + " · " + state;
      dots[i].classList.toggle("rv-done", answered);
      dots[i].setAttribute("aria-label", "Question " + (i + 1) + ", " + state);
      if (i === at) dots[i].setAttribute("aria-current", "step");
      else dots[i].removeAttribute("aria-current");
    });
    count.replaceChildren(total - open + " of " + total, make("span", { className: "rv-wide", textContent: " answered" }), open ? " · " + open + " left" : "");
    count.disabled = !open;
    approve.disabled = open > 0;
    document.body.style.paddingBottom = bar.offsetHeight + 24 + "px";
  };
  const finish = (message, closable) => {
    done = true;
    clearInterval(timer);
    clearInterval(beat);
    const closing = closable && settings.close;
    const tail = closing ? " This tab closes in 3 seconds." : closable ? " You can close this tab." : "";
    const said = make("span", { className: "rv-count", "aria-live": "polite", textContent: message + tail });
    bar.replaceChildren(said);
    if (!closing) return;
    setTimeout(() => {
      window.close();
      setTimeout(() => { said.textContent = message + " You can close this tab."; }, 500);
    }, 3000);
  };
  const send = async (verdict) => {
    status.textContent = "";
    const answers = Object.fromEntries(fields.map((f) => [f.id, { choice: f.choice(), note: f.note() }]));
    const reply = await fetch("answers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ verdict, answers, comment: comment.value }),
    }).catch(() => null);
    if (reply && reply.ok) finish("Sent to the agent.", true);
    else status.textContent = reply ? await reply.text() : "Not sent: the agent has stopped waiting.";
  };
  const end = settings.end;
  const two = (n) => String(n).padStart(2, "0");
  const tick = () => {
    const s = Math.max(0, Math.ceil((end - Date.now()) / 1000));
    const minutes = s >= 3600 ? Math.floor(s / 3600) + ":" + two(Math.floor(s / 60) % 60) : Math.floor(s / 60);
    clock.textContent = minutes + ":" + two(s % 60) + " left";
    clock.classList.toggle("rv-soon", s < 300);
    if (s || done) return;
    if (dirty) finish("Time is up: nothing was sent. Copy what you need before you close this tab.", false);
    else finish("Time is up: nothing was sent.", true);
  };
  fields.forEach((f, i) => f.box.addEventListener("focusin", () => { at = i; refresh(); }));
  document.addEventListener("input", () => { dirty = true; refresh(); });
  const beat = setInterval(async () => {
    const alive = await fetch("alive").then((r) => r.ok).catch(() => false);
    misses = alive ? 0 : misses + 1;
    if (misses > 1 && !done) finish("The agent stopped waiting: nothing was sent. Ask it to open the page again.", false);
  }, 5000);
  const timer = setInterval(tick, 500);
  refresh();
  tick();
})
"""


class Asks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[tuple[str, list[str]]] = []
        self.templates = 0
        self.unusable = ""

    def handle_starttag(self, tag, attrs):
        given = dict(attrs)
        self.templates += tag == "template"
        if tag == "meta" and (given.get("http-equiv") or "").strip().lower() == "content-security-policy":
            self.unusable = "its Content-Security-Policy <meta> blocks the added script"
        if tag == "base" and given.get("href"):
            self.unusable = "its <base href> sends the answers somewhere else"
        if "data-ask" in given:
            if self.templates:
                self.unusable = "a data-ask inside <template> is never shown"
            options = [o.strip() for o in (given.get("data-options") or "").split("|") if o.strip()]
            self.found.append(((given["data-ask"] or "").strip(), options))

    def handle_endtag(self, tag):
        if tag == "template" and self.templates:
            self.templates -= 1


def asked(text: str) -> dict[str, list[str]]:
    reader = Asks()
    reader.feed(text)
    if reader.unusable:
        raise ValueError(f"the answer fields cannot work on this page: {reader.unusable}")
    questions = dict(reader.found)
    if not questions or "" in questions or len(questions) < len(reader.found):
        raise ValueError('mark each question with its own data-ask="id" (none found, an empty id or one used twice)')
    return questions


def settings(page: Path) -> dict:
    found = dict(DEFAULTS)
    for folder in reversed([page.parent, *page.parent.parents][:4]):
        file = folder / SETTINGS_FILE
        if not file.is_file():
            continue
        for line in filter(str.strip, file.read_text(encoding="utf-8").splitlines()):
            key, _, value = (part.strip() for part in line.partition(":"))
            if key == "close" and value in ("true", "false"):
                found["close"] = value == "true"
            elif key == "minutes" and NUMBER.fullmatch(value) and 0 < float(value) <= 1440:
                found["minutes"] = float(value)
            else:
                raise ValueError(f"{file}: {line.strip()!r} is not `minutes: <up to 1440>` or `close: true|false`")
    return found


def toon(value: str) -> str:
    value = value.encode("utf-8", "replace").decode("utf-8")
    clean = "".join(c for c in value if c >= " " or c in "\n\r\t")
    plain = (clean and clean == clean.strip() and not clean.startswith("-") and not any(c in clean for c in ',:"\\[]{}\n\r\t')
             and clean not in {"true", "false", "null"} and not NUMBER.fullmatch(clean))
    return clean if plain else json.dumps(clean, ensure_ascii=False)


def answered(body: object, questions: dict[str, list[str]]) -> str:
    if not isinstance(body, dict):
        raise ValueError(NOT_AN_ANSWER)
    verdict, answers, comment = body.get("verdict"), body.get("answers"), body.get("comment", "")
    if verdict not in VERDICTS or not isinstance(answers, dict) or not isinstance(comment, str) or set(answers) - set(questions):
        raise ValueError(NOT_AN_ANSWER)
    rows = []
    for name, options in questions.items():
        given = answers.get(name, {})
        if not isinstance(given, dict):
            raise ValueError(NOT_AN_ANSWER)
        choice, note = str(given.get("choice", "")).strip(), str(given.get("note", "")).strip()
        if choice and options and choice not in options:
            raise ValueError(f"{name}: not one of its options")
        if verdict == "approved" and not choice:
            raise ValueError(f"{name} has no answer: answer it, or ask for changes")
        rows.append((name, choice, note))
    lines = [f"verdict: {verdict}", f"answers[{len(rows)}]{{id,choice,note}}:"]
    lines += [f"  {','.join(map(toon, row))}" for row in rows]
    return "\n".join([*lines, f"comment: {toon(comment.strip())}"]) + "\n"


def with_fields(text: str, end: int, close: bool) -> str:
    added = f"<style>{STYLE}</style><script>{SCRIPT}({json.dumps({'end': end, 'close': close})});</script>"
    before, closing, after = text.rpartition("</body>")
    return before + added + closing + after if closing else text + added


def beside(page: Path, limit: int = FOLDER_LIMIT) -> dict[str, tuple[bytes, str]]:
    folder, found, total = page.parent, {}, 0
    for file in folder.rglob("*"):
        name = file.relative_to(folder)
        if not file.is_file() or any(part.startswith(".") for part in name.parts) or not file.resolve().is_relative_to(folder):
            continue
        total += file.stat().st_size
        if total > limit:
            raise ValueError(f"{folder}: too much beside the page to serve: give the page its own report folder")
        found[name.as_posix()] = (file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")
    return found


def handler(page: str, token: str, files: dict[str, tuple[bytes, str]], questions: dict[str, list[str]],
            done: list[str], stop: threading.Event) -> type[BaseHTTPRequestHandler]:
    base = f"/{token}/"

    class Page(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:
            """Log nothing: a request line holds the one-time token."""

        def reply(self, status: int, body: bytes, kind: str = "text/plain; charset=utf-8", policy: str = "") -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if policy:
                self.send_header("Content-Security-Policy", policy)
            self.end_headers()
            self.wfile.write(body)

        def inside(self) -> str | None:
            host, port = self.server.server_address[:2]
            path = unquote(urlsplit(self.path).path)
            if self.headers.get("Host") != f"{host}:{port}" or not path.startswith(base):
                return None
            return path[len(base):]

        def do_GET(self) -> None:
            name = self.inside()
            if name == "alive":
                return self.reply(204, b"")
            found = files.get(name)
            if found is None:
                return self.reply(404, b"not found")
            self.reply(200, *found, policy="" if name == page else "sandbox")

        def do_POST(self) -> None:
            if self.inside() != "answers":
                return self.reply(404, b"not found")
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, b"send JSON")
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= LIMIT:
                    return self.reply(413, b"too long")
                done.append(answered(json.loads(self.rfile.read(size)), questions))
            except ValueError as error:
                return self.reply(400, str(error).encode())
            self.reply(200, b"sent")
            stop.set()

    return Page


def review(page: Path, minutes: float | None, show: bool) -> int:
    text = page.read_text(encoding="utf-8")
    saved = page.with_suffix(".answers.toon")
    saved.unlink(missing_ok=True)
    questions = asked(text)
    config = settings(page)
    if minutes is not None:
        config["minutes"] = minutes
    files = beside(page)
    end = round((time.time() + config["minutes"] * 60) * 1000)
    files[page.name] = (with_fields(text, end, config["close"]).encode(), "text/html; charset=utf-8")
    done: list[str] = []
    stop = threading.Event()
    token = secrets.token_urlsafe(16)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler(page.name, token, files, questions, done, stop)) as server:
        url = f"http://127.0.0.1:{server.server_address[1]}/{token}/{quote(page.name)}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"Review page: {url}", file=sys.stderr, flush=True)
        if show:
            webbrowser.open(url)
        sent = stop.wait(config["minutes"] * 60)
        server.shutdown()
    if not sent:
        print("no answer: the page was not sent before the timeout", file=sys.stderr)
        return 3
    print(done[0], end="", flush=True)
    try:
        saved.write_text(done[0], encoding="utf-8")
    except OSError as error:
        print(f"could not save {saved.name}, the answers are above: {error}", file=sys.stderr)
    return 0


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve() / "report"
        folder.mkdir()
        page = folder / "design.html"
        page.write_text('<body><dl><dd data-ask="db" data-options="SQLite, one file|PostgreSQL">Database</dd></dl>'
                        '<p data-ask="budget">Budget</p></body>', encoding="utf-8")
        (folder / "shot.png").write_bytes(b"png")
        (folder / ".env").write_text("secret", encoding="utf-8")
        (folder.parent / "outside.txt").write_text("secret", encoding="utf-8")
        (folder / "link.txt").symlink_to(folder.parent / "outside.txt")
        choice, why = "SQLite, one file", "keep it low"
        assert list(asked(page.read_text(encoding="utf-8")).items()) == [("db", [choice, "PostgreSQL"]), ("budget", [])]
        assert sorted(beside(page)) == ["design.html", "shot.png"]
        with contextlib.suppress(ValueError):
            beside(page, limit=1)
            raise AssertionError("an oversized folder was accepted")
        for bad in ("<body></body>", '<p data-ask=""></p>', '<p data-ask="a"></p><p data-ask="a"></p>'):
            with contextlib.suppress(ValueError):
                asked(bad)
                raise AssertionError(bad)
        assert toon("500") == '"500"' and toon(why) == why and toon("a\nb") == '"a\\nb"'

        assert settings(page) == {"minutes": 120.0, "close": True}
        (folder.parent / SETTINGS_FILE).write_text("minutes: 30\nclose: false\n", encoding="utf-8")
        (folder / SETTINGS_FILE).write_text("minutes: 5\n", encoding="utf-8")
        assert settings(page) == {"minutes": 5.0, "close": False}
        for bad in ("minute: 5", "minutes: 0", "minutes: 99999", "minutes: soon", "close: yes"):
            (folder / SETTINGS_FILE).write_text(bad, encoding="utf-8")
            with contextlib.suppress(ValueError):
                settings(page)
                raise AssertionError(bad)
        with contextlib.redirect_stderr(io.StringIO()):
            assert main([str(page), "--no-open"]) == 2
        (folder / SETTINGS_FILE).unlink()

        good = {"verdict": "approved", "comment": "",
                "answers": {"db": {"choice": choice}, "budget": {"choice": "500", "note": why}}}
        def address(said: io.StringIO):
            for _ in range(200):
                if "Review page: " in said.getvalue():
                    break
                time.sleep(0.05)
            return urlsplit(said.getvalue().split("Review page: ")[1].split()[0])

        err, out, result = io.StringIO(), io.StringIO(), []
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            worker = threading.Thread(target=lambda: result.append(main([str(page), "--no-open", "--timeout", "1"])))
            worker.start()
            url = address(err)
            root = url.path.rsplit("/", 1)[0]

            def ask(method: str, path: str, body: str | None = None, **headers: str) -> tuple[int, bytes, http.client.HTTPMessage]:
                link = http.client.HTTPConnection(url.netloc, timeout=10)
                link.request(method, path, body=body, headers=headers)
                got = link.getresponse()
                return got.status, got.read(), got.headers

            def send(payload: object, kind: str = "application/json", **headers: str) -> int:
                return ask("POST", f"{root}/answers", json.dumps(payload), **{"Content-Type": kind}, **headers)[0]

            status, text, sent = ask("GET", url.path)
            assert status == 200 and b"data-ask" in text and b"rv-bar" in text
            given = re.search(rb'\{"end": (\d+), "close": false\}', text)
            assert given and 0 < int(given[1]) / 1000 - time.time() <= 60
            assert sent["X-Content-Type-Options"] == "nosniff" and sent["Content-Security-Policy"] is None
            status, text, sent = ask("GET", f"{root}/shot.png")
            assert (status, text, sent["Content-Security-Policy"]) == (200, b"png", "sandbox")
            assert "rv-bar" not in page.read_text(encoding="utf-8")
            assert ask("GET", f"{root}/alive")[:2] == (204, b"")
            for path in ("/design.html", f"{root}/.env", f"{root}/../outside.txt", f"{root}/%2e%2e/outside.txt", f"{root}/missing", f"{root}/link.txt"):
                assert ask("GET", path)[0] == 404, path
            for path in (url.path, f"{root}/alive"):
                assert ask("GET", path, Host="evil.example")[0] == 404, path
            assert send(good, kind="text/plain") == 415
            assert send(good, Host="evil.example") == 404
            assert send({**good, "answers": {"db": {"choice": choice}}}) == 400
            assert send({**good, "answers": {"db": {"choice": "MySQL"}}, "verdict": "changes"}) == 400
            assert send({**good, "answers": {"nope": {}}}) == 400
            assert send([1]) == 400 and send({**good, "verdict": "yes"}) == 400
            assert worker.is_alive()
            assert send(good) == 200
            worker.join(10)
        wanted = 'verdict: approved\nanswers[2]{id,choice,note}:\n  db,"SQLite, one file",""\n  budget,"500",keep it low\ncomment: ""\n'
        assert result == [0] and out.getvalue() == wanted, (result, out.getvalue())
        assert page.with_suffix(".answers.toon").read_text(encoding="utf-8") == wanted

        err, out, result = io.StringIO(), io.StringIO(), []
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            worker = threading.Thread(target=lambda: result.append(main([str(page), "--no-open", "--timeout", "1"])))
            worker.start()
            url = address(err)
            root = url.path.rsplit("/", 1)[0]
            page.with_suffix(".answers.toon").unlink(missing_ok=True)
            page.with_suffix(".answers.toon").mkdir()
            assert send({**good, "comment": "lost \ud800"}) == 200
            worker.join(10)
        assert result == [0] and "comment: lost ?" in out.getvalue() and "could not save" in err.getvalue(), (result, err.getvalue())
        page.with_suffix(".answers.toon").rmdir()

        page.with_suffix(".answers.toon").write_text(wanted, encoding="utf-8")
        for broken in ('<meta http-equiv="Content-Security-Policy" content="default-src \'self\'"><p data-ask="a">A</p>',
                       '<base href="https://example.com/"><p data-ask="a">A</p>', '<template><p data-ask="a">A</p></template>'):
            (folder / "broken.html").write_text(broken, encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()) as said:
                assert main([str(folder / "broken.html"), "--no-open", "--timeout", "0.001"]) == 2, broken
            assert "answer fields cannot work" in said.getvalue(), said.getvalue()
        assert asked('<template></template><base target="_blank"><p data-ask="a">A</p>') == {"a": []}

        with contextlib.redirect_stderr(io.StringIO()):
            assert main([str(page), "--no-open", "--timeout", "0.001"]) == 3
            assert not page.with_suffix(".answers.toon").exists(), "an earlier approval outlived a round with no answer"
            (folder / "empty.html").write_text("<body></body>", encoding="utf-8")
            assert main([str(folder / "empty.html"), "--no-open"]) == 2
            assert main([str(folder / "gone.html"), "--no-open"]) == 2
    print("selftest ok")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", nargs="?", help="the HTML page with data-ask questions")
    ap.add_argument("--timeout", type=float, help="minutes to wait, over review.toon (default 120)")
    ap.add_argument("--no-open", action="store_true", help="print the address without opening a browser")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.page:
        ap.error("give the HTML page")
    try:
        return review(Path(args.page).resolve(), args.timeout, not args.no_open)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    with contextlib.suppress(AttributeError):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
