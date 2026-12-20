#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Persistent mode: keep one agent session working until its goal's checks pass, without questions.

  persist.py start "<goal>" --check "<command>" [--check ...] [--max-rounds N] [--hold]
  persist.py task add "<title>" --est MIN [--after ID] [--after ID]   # prints the new id
  persist.py task start ID [--by AGENT]
  persist.py task note ID "<text>"
  persist.py task finish ID --note "<result>"
  persist.py task drop ID --note "<why>"
  persist.py task retry ID --note "<why>"         # its agent was stopped: ready for another one
  persist.py summary [--every MIN]                # what happened in the last MIN minutes, posted to the board
  persist.py watch [--every MIN] [--stuck MIN]    # a summary every MIN minutes until the goal closes;
                                                  # exits 3 when a running task has been quiet for --stuck
  persist.py assume "<choice>" --why "<reason>"   # a decision made instead of a question
  persist.py owner "<item>"                       # a step only the owner may take
  persist.py wait                                 # the next turn end waits on a background command
  persist.py status
  persist.py done                                 # run every check; all pass closes the goal
  persist.py stop "<why>"                         # close it unfinished; refused under --hold
  persist.py hook                                 # Stop and PreToolUse(AskUserQuestion), JSON on stdin
  persist.py --selftest

One state file per session under $XDG_STATE_HOME/agent-kit/persist (default ~/.local/state), never in
the repo. The session is --session, else $CLAUDE_CODE_SESSION_ID, else the working directory. With no
open goal the hook stays silent. The hook never runs a check; only `done` does. Any number of agents may
update tasks at once: every write happens under a lock.

With PAPERCLIP_API_KEY and PAPERCLIP_COMPANY_ID set, tasks and summaries are mirrored to a Paperclip board
(board/compose.yaml runs one in a container; PAPERCLIP_API_URL points elsewhere). Updates queue in the
state file, so a board that is down delays them and never stops the work. The key is never stored.
"""
import argparse
import contextlib
import hashlib
import http.server
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

MAX_ROUNDS = 30
CHECK_TIMEOUT = 1800
TAIL = 1500
EVERY = 15
STUCK = 20
IDLE_LIMIT = 6 * 3600
LOCK_WAIT = 10
BOARD_TIMEOUT = 5
BOARD_BUDGET = 5
BOARD_CLOSING_BUDGET = 60
BOARD_PAUSE = 60
BOARD_URL = "http://localhost:3110"
BOARD_RETRY = {401, 403, 408, 429}
OPEN_TASKS = ("todo", "running")


def state_path(session=None):
    key = session or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not key:
        key = "cwd-" + hashlib.sha256(os.getcwd().encode()).hexdigest()[:16]
    root = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    return root / "agent-kit/persist" / (re.sub(r"[^A-Za-z0-9_-]", "_", key) + ".json")


def load(path):
    for _ in range(20):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            return state if isinstance(state, dict) and {"status", "rounds", "outbox"} <= state.keys() else None
        except PermissionError:
            time.sleep(0.02)
        except (OSError, ValueError):
            return None
    return None


def save(path, state):
    """Write atomically, readable and writable by this user only: `done` runs the checks stored here."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    with open(os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    for attempt in range(20):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.02)


def try_lock(handle):
    try:
        if os.name == "nt":
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


@contextlib.contextmanager
def locked(path, name="lock", wait=LOCK_WAIT):
    """Hold an OS lock, which ends with the process that holds it. Yields False when it is taken and wait is 0."""
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + wait
    with path.with_suffix(f".{name}").open("a+b") as handle:
        while not (mine := try_lock(handle)) and time.monotonic() < deadline:
            time.sleep(0.02)
        if not mine and wait:
            raise TimeoutError(f"state is locked: {path}")
        try:
            yield mine
        finally:
            if mine and os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def is_open(state):
    return bool(state) and state.get("status") == "open"


def find_task(state, task_id):
    return next((t for t in state["tasks"] if t["id"] == task_id), None)


def is_ready(state, task):
    waits = [find_task(state, i) for i in task["after"]]
    return task["status"] == "todo" and all(w["status"] not in OPEN_TASKS for w in waits)


def stuck_tasks(state, minutes):
    limit = time.time() - minutes * 60
    return [t for t in state["tasks"] if t["status"] == "running" and t["updated"] < limit]


def log(state, text):
    state["log"].append({"at": time.time(), "text": text})


def ago(seconds):
    minutes = int(seconds // 60)
    return f"{minutes // 60}h{minutes % 60:02d}m" if minutes >= 60 else f"{minutes}m"


def clock(task, now):
    spent = now - task["began"]
    over = ", over its estimate" if spent > task["est"] * 60 else ""
    return f"{ago(spent)} of ~{ago(task['est'] * 60)}{over}"


def minutes_left(state, now):
    """The longest chain of open tasks, by estimate: what is left if every ready task runs at once."""
    ends = {}
    for t in state["tasks"]:
        left = t["est"] if t["status"] in OPEN_TASKS else 0
        if t["status"] == "running":
            left = max(0, left - (now - t["began"]) / 60)
        ends[t["id"]] = left + max((ends[i] for i in t["after"]), default=0)
    return max(ends.values(), default=0)


def summary(state, every=EVERY, now=None):
    now = now or time.time()
    tasks = state["tasks"]
    finished = [t for t in tasks if t["status"] == "finished"]
    lines = [f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(now))}  {state['goal']}",
             f"{state['status']}, {ago(now - state['started'])} in, {len(finished)} of {len(tasks)} tasks finished"
             + (f", ~{ago(minutes_left(state, now) * 60)} left" if minutes_left(state, now) else "")]

    def section(title, rows):
        if rows:
            lines.extend(["", title, *(f"- {row}" for row in rows)])

    section(f"Last {every} min", [e["text"] for e in state["log"] if e["at"] > now - every * 60] or ["no updates"])
    section("Running", [f"#{t['id']} {t['title']} ({t['by'] or 'lead'}, {clock(t, now)}, last update {ago(now - t['updated'])} ago)"
                        for t in tasks if t["status"] == "running"])
    section("Ready to start", [f"#{t['id']} {t['title']} (~{ago(t['est'] * 60)})" for t in tasks if is_ready(state, t)])
    section("Failing checks", state["failed"])
    section("Decided without asking", [f"{a['choice']}: {a['why']}" for a in state["assumed"]])
    section("Waiting for you", state["owner"])
    return "\n".join(lines)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could carry the API key to another host, so it counts as an error."""

    def redirect_request(self, *args):
        return None


def board_on():
    return bool(os.environ.get("PAPERCLIP_API_KEY") and os.environ.get("PAPERCLIP_COMPANY_ID"))


def call_board(method, route, body=None):
    """Returns (verdict, reply): "ok", "refused" for a request the board rejects, "later" for one to retry."""
    url = (os.environ.get("PAPERCLIP_API_URL") or BOARD_URL).rstrip("/").removesuffix("/api")
    if not url.startswith(("http://", "https://")):
        return "later", "PAPERCLIP_API_URL is not an http(s) address"
    request = urllib.request.Request(f"{url}/api/{route}", body and json.dumps(body).encode(), method=method, headers={
        "Authorization": f"Bearer {os.environ['PAPERCLIP_API_KEY']}", "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=BOARD_TIMEOUT) as r:
            reply = json.loads(r.read() or b"{}")
            return "ok", reply if isinstance(reply, dict) else {}
    except urllib.error.HTTPError as e:
        verdict = "refused" if 400 <= e.code < 500 and e.code not in BOARD_RETRY else "later"
        return verdict, f"HTTP {e.code} {e.read(300).decode(errors='replace')}"
    except ValueError:
        return "refused", "the reply is not JSON"
    except OSError as e:
        return "later", str(e)


def queue(state, kind, task_id=0, text=""):
    if board_on():
        if kind == "note" and not task_id:
            state["outbox"] = [op for op in state["outbox"] if (op["kind"], op["task"]) != ("note", 0)]
        state["outbox"].append({"kind": kind, "task": task_id, "text": text})


def board_request(state, op):
    """The request for one queued update, or None when its task never reached the board.

    Issues belong to the key's owner: the board wants an assignee on work in progress, and a person as
    assignee keeps it from starting an agent of its own. So the first request asks who that is.
    """
    remote = state["remote"]
    if not state.get("board_user"):
        return "GET", "cli-auth/me"
    issue = remote.get(str(op["task"]))
    if op["kind"] == "create":
        body = {"title": op["text"][:240], "status": "todo", "assigneeUserId": state["board_user"]}
        if op["task"]:
            waits = [remote[str(i)] for i in find_task(state, op["task"])["after"] if str(i) in remote]
            body.update(parentId=remote.get("0"), blockedByIssueIds=waits)
        return "POST", f"companies/{os.environ['PAPERCLIP_COMPANY_ID']}/issues", body
    if issue is None:
        return None
    if op["kind"] == "note":
        return "POST", f"issues/{issue}/comments", {"body": op["text"]}
    status = {"claim": "in_progress", "finish": "done", "drop": "cancelled", "retry": "todo"}[op["kind"]]
    return "PATCH", f"issues/{issue}", {"status": status, "comment": op["text"]}


def sync(path, budget=BOARD_BUDGET):
    """Send the queued board updates in order. One process sends; the others leave their updates to it.

    It stops after `budget` seconds, and after a failure nobody tries again for BOARD_PAUSE seconds, so a
    slow or dead board costs the work a few seconds at most. The final update ignores the pause.
    """
    if not board_on():
        return
    deadline = time.monotonic() + budget
    with locked(path, "board", wait=0) as mine:
        while mine and time.monotonic() < deadline:
            state = load(path)
            if not state or not state["outbox"]:
                return
            if budget == BOARD_BUDGET and time.time() < state.get("board_pause", 0):
                return
            op = state["outbox"][0]
            request = board_request(state, op)
            verdict, reply = call_board(*request) if request else ("refused", "the task is not on the board")
            with locked(path):
                state = load(path)
                asked_owner = not state.get("board_user") and request == ("GET", "cli-auth/me")
                if asked_owner and verdict == "ok" and reply.get("userId"):
                    state["board_user"] = reply["userId"]
                elif asked_owner or verdict == "later":
                    verdict = "later"
                    state["board_pause"] = time.time() + BOARD_PAUSE
                else:
                    state["outbox"].remove(op)
                    if verdict == "ok" and op["kind"] == "create" and reply.get("id"):
                        state["remote"][str(op["task"])] = reply["id"]
                save(path, state)
            if verdict == "later":
                print(f"board not reachable, updates stay queued: {reply}", file=sys.stderr)
                return
            if verdict == "refused":
                print(f"board refused {op['kind']} for #{op['task']}: {reply}", file=sys.stderr)


def change_task(state, args):
    """Apply one task command. Returns an error message, or None."""
    if args.action == "add":
        missing = [i for i in args.after if not find_task(state, i)]
        if missing:
            return f"no task {missing[0]} to wait for"
        task = {"id": len(state["tasks"]) + 1, "title": args.title, "after": args.after, "status": "todo",
                "by": "", "est": args.est, "began": 0, "updated": time.time()}
        state["tasks"].append(task)
        queue(state, "create", task["id"], task["title"])
        print(task["id"])
        return None
    task = find_task(state, args.id)
    if not task:
        return f"no task {args.id}"
    if args.action == "start":
        if not is_ready(state, task):
            return f"task {args.id} is {task['status']}" + (f", waits for {task['after']}" if task["after"] else "")
        task.update(status="running", by=args.by, began=time.time())
        log(state, f"#{task['id']} started: {task['title']}" + (f" ({args.by})" if args.by else ""))
        queue(state, "claim", task["id"], f"Started by {args.by or 'the lead'}")
    elif args.action == "retry" and task["status"] != "running":
        return f"task {args.id} is {task['status']}, not running"
    elif task["status"] not in OPEN_TASKS:
        return f"task {args.id} is already {task['status']}"
    else:
        word = {"note": "update", "finish": "finished", "drop": "dropped", "retry": "restarted"}[args.action]
        if args.action != "note":
            task["status"] = "todo" if args.action == "retry" else word
        took = f" ({clock(task, time.time())})" if args.action == "finish" and task["began"] else ""
        log(state, f"#{task['id']} {word}: {task['title']}: {args.note}{took}")
        queue(state, args.action, task["id"], args.note)
    task["updated"] = time.time()
    return None


def post_summary(path, every):
    with locked(path):
        state = load(path)
        text = summary(state, every)
        queue(state, "note", 0, text)
        save(path, state)
    with path.with_suffix(".md").open("a", encoding="utf-8") as f:
        f.write(text + "\n\n---\n\n")
    print(text, flush=True)
    sync(path)


def watch(path, every, stuck=STUCK):
    """Returns the exit code. Ending is the alarm: a background command that exits wakes the session."""
    while True:
        deadline = time.time() + every * 60
        while time.time() < deadline:
            state = load(path)
            if not is_open(state):
                sync(path, BOARD_CLOSING_BUDGET)
                return 0
            quiet = stuck_tasks(state, stuck)
            if quiet:
                post_summary(path, every)
                for t in quiet:
                    print(f"STUCK #{t['id']} {t['title']} ({t['by'] or 'lead'}): no update for "
                          f"{ago(time.time() - t['updated'])}. Stop its agent, then "
                          f"`persist.py task retry {t['id']} --note \"<why>\"` and start watch again.")
                return 3
            time.sleep(min(5, max(0.01, deadline - time.time())))
        state = load(path)
        if not is_open(state):
            sync(path, BOARD_CLOSING_BUDGET)
            return 0
        last = max([state["started"], *(e["at"] for e in state["log"])])
        post_summary(path, every)
        if time.time() - last > IDLE_LIMIT:
            print(f"no updates for {ago(IDLE_LIMIT)}, so the summaries stop here")
            return 0


def report(state):
    lines = [f"{state['status']}: {state['goal']}"]
    lines += [f"  check   {c}" for c in state["checks"]]
    lines += [f"  task    #{t['id']} {'ready' if is_ready(state, t) else t['status']}: {t['title']}" for t in state["tasks"]]
    lines += [f"  assumed {a['choice']} ({a['why']})" for a in state["assumed"]]
    lines += [f"  owner   {o}" for o in state["owner"]]
    if state.get("why"):
        lines.append(f"  why     {state['why']}")
    return "\n".join(lines)


def run_check(command, cwd):
    posix = os.name != "nt"
    with tempfile.TemporaryFile() as output:
        try:
            process = subprocess.Popen(command, shell=True, cwd=cwd, stdin=subprocess.DEVNULL, stdout=output,  # NOSONAR
                                       stderr=subprocess.STDOUT, start_new_session=posix)
        except OSError as e:
            return False, str(e)
        try:
            code = process.wait(CHECK_TIMEOUT)
        except subprocess.TimeoutExpired:
            if posix:
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.wait()
            return False, f"timed out after {CHECK_TIMEOUT}s"
        output.seek(0, os.SEEK_END)
        output.seek(max(0, output.tell() - TAIL))
        return code == 0, output.read().decode(errors="replace")


def run_checks(state):
    """Run every check, outside the lock. Returns the ones that fail."""
    failed = []
    for command in state["checks"]:
        ok, output = run_check(command, state["cwd"])
        print(f"{'ok  ' if ok else 'FAIL'} {command}")
        if not ok:
            failed.append(command)
            print(output)
    return failed


def open_tasks(state):
    return [f"task #{t['id']} is {t['status']}: {t['title']}" for t in state["tasks"] if t["status"] in OPEN_TASKS]


def on_stop(payload, state):
    tasks = payload.get("background_tasks") or []
    waiting = state.pop("waiting", False)
    if payload.get("session_crons") or any(t.get("type") != "shell" for t in tasks) or (tasks and waiting):
        return None
    state["rounds"] += 1
    if state["rounds"] > state["max_rounds"]:
        state["status"] = "capped"
        queue(state, "drop", 0, summary(state))
        return {"systemMessage": f"persistent mode gave up after {state['max_rounds']} rounds, "
                                 f"goal not reached: {state['goal']}"}
    failed = "; ".join(state["failed"]) or "`done` has not passed yet"
    shells = ("A background command is running; if it ends by itself and nothing else is ready, run "
              "`persist.py wait`, then end the turn. " if tasks else "")
    return {"decision": "block", "reason": (
        f"Persistent mode, round {state['rounds']}/{state['max_rounds']}. Goal: {state['goal']}. "
        f"Open: {failed}. {shells}Take the next ready step now, independent steps in parallel. A question in chat counts "
        "as stopping: don't ask, research it, pick the best practice, log it with `persist.py assume`. Needs the owner: log it with "
        "`persist.py owner` and go on with the rest. Finished: `persist.py done`. "
        + ("Only owner steps left: start the next improvement; this goal can't be stopped early."
           if state.get("hold") else
           "If the user asked to stop, or only owner steps are left: `persist.py stop \"<why>\"`."))}


def on_question(state):
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": (
            f"Persistent mode is on (goal: {state['goal']}), so nobody answers questions. Research the "
            "choice, take the best-practice option that is easiest to undo, log it with "
            "`persist.py assume`, and go on. This is no approval: if the question asks leave for a step "
            "that can't be undone or leaves the machine, don't take the step; log it with "
            "`persist.py owner` and do other work.")}}


def hook(payload):
    """The hook's reply, or None. It runs in every session, so a fault here must never reach the user's work."""
    try:
        return answer_hook(payload)
    except Exception as e:
        print(f"agent-kit persist hook skipped: {e!r}", file=sys.stderr)
        return None


def answer_hook(payload):
    session = payload.get("session_id")
    if not session:
        return None
    path = state_path(session)
    if not is_open(load(path)):
        return None
    event = payload.get("hook_event_name")
    if event == "PreToolUse" and payload.get("tool_name") == "AskUserQuestion":
        return on_question(load(path))
    if event == "Stop":
        with locked(path):
            state = load(path)
            if not is_open(state):
                return None
            out = on_stop(payload, state)
            save(path, state)
        return out
    return None


class FakeBoard(http.server.BaseHTTPRequestHandler):
    """Stands in for Paperclip in the selftest: records each request, rejects comments that say so."""
    seen = []

    def answer(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.command != "GET":
            self.seen.append((self.command, self.path, body))
        self.send_response(422 if body.get("body") == "reject me" else 200)
        self.end_headers()
        self.wfile.write(json.dumps({"id": f"issue-{len(self.seen)}", "userId": "me"}).encode())

    do_GET = do_POST = do_PATCH = answer

    def log_message(self, *args):
        pass


def selftest():
    for name in ("PAPERCLIP_API_KEY", "PAPERCLIP_COMPANY_ID", "PAPERCLIP_API_URL"):
        os.environ.pop(name, None)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["XDG_STATE_HOME"] = tmp
        flag = Path(tmp) / "flag"
        check = f'"{sys.executable}" -c "import pathlib,sys; sys.exit(not pathlib.Path(sys.argv[1]).exists())" "{flag}"'
        stop = {"session_id": "a", "hook_event_name": "Stop"}
        ask = {"session_id": "a", "hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion"}

        def cli(*args):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return main(["--session", "a", *args])

        def tell(event):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                main(["--session", "a", *event])
            return out.getvalue()

        assert hook(stop) is None and hook(ask) is None and hook({}) is None
        assert cli("done") == 1
        assert cli("start", "g", "--check", check, "--max-rounds", "3") == 0
        assert cli("start", "other", "--check", check) == 1
        assert os.name == "nt" or state_path("a").stat().st_mode & 0o077 == 0
        assert hook(ask)["hookSpecificOutput"]["permissionDecision"] == "deny"
        assert hook({**ask, "tool_name": "Bash"}) is None
        assert hook({**stop, "session_id": "b"}) is None
        shell = {**stop, "background_tasks": [{"id": "x", "type": "shell"}]}
        assert hook({**stop, "background_tasks": [{"id": "x", "type": "subagent"}]}) is None
        assert cli("wait") == 0 and hook(shell) is None
        assert "persist.py wait" in hook(shell)["reason"]
        assert hook(stop)["decision"] == "block"
        assert cli("done") == 1
        assert check in hook(stop)["reason"]
        assert "systemMessage" in hook(stop) and hook(stop) is None
        assert load(state_path("a"))["status"] == "capped"
        assert cli("start", "g", "--check", check) == 0
        assert cli("assume", "sqlite", "--why", "one user") == 0 and cli("owner", "merge") == 0
        flag.touch()
        assert cli("done") == 0
        assert hook(stop) is None and hook(ask) is None
        text = report(load(state_path("a")))
        assert "done: g" in text and "sqlite (one user)" in text and "owner   merge" in text
        assert cli("start", "g", "--check", check) == 0 and cli("stop", "user asked") == 0
        assert cli("start", "g", "--check", check, "--hold") == 0 and cli("stop", "waiting") == 1
        assert "persist.py stop" not in hook(stop)["reason"] and cli("done") == 0
        assert hook(stop) is None

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeBoard)
        os.environ.update(PAPERCLIP_API_KEY="k", PAPERCLIP_COMPANY_ID="c", PAPERCLIP_API_URL="http://127.0.0.1:1")
        assert cli("start", "g", "--check", check) == 0
        assert cli("task", "add", "api", "--est", "5") == 0 and cli("task", "add", "ui", "--est", "90", "--after", "1") == 0
        assert cli("task", "add", "x", "--est", "1", "--after", "9") == 1 and cli("task", "start", "2") == 1
        assert len(load(state_path("a"))["outbox"]) == 3
        assert cli("status") == 0 and load(state_path("a"))["board_pause"] > time.time()
        with locked(state_path("a")):
            save(state_path("a"), {**load(state_path("a")), "board_pause": 0})
        os.environ["PAPERCLIP_API_URL"] = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        assert cli("task", "start", "1", "--by", "dev") == 0 and cli("task", "start", "1") == 1
        assert cli("task", "finish", "1", "--note", "12 tests pass") == 0
        assert cli("done") == 1 and "#2 todo" not in tell(["status"]) and "#2 ready" in tell(["status"])
        text = tell(["summary"])
        assert "1 of 2 tasks finished" in text and "12 tests pass" in text and "#2 ui (~1h30m)" in text and "~1h30m left" in text
        assert "(0m of ~5m)" in text and minutes_left(load(state_path("a")), time.time()) == 90
        assert "over its estimate" in clock({"began": 0, "est": 5}, 600)
        assert cli("task", "note", "2", "reject me") == 0 and not load(state_path("a"))["outbox"]
        sent = FakeBoard.seen
        assert [m for m, _, _ in sent[:5]] == ["POST", "POST", "POST", "PATCH", "PATCH"]
        assert sent[2][2] == {"title": "ui", "status": "todo", "assigneeUserId": "me", "parentId": "issue-1",
                              "blockedByIssueIds": ["issue-2"]}
        assert sent[4] == ("PATCH", "/api/issues/issue-2", {"status": "done", "comment": "12 tests pass"})
        assert any(path == "/api/issues/issue-1/comments" for _, path, _ in sent)

        def add_note(n):
            with locked(state_path("a")):
                state = load(state_path("a"))
                log(state, f"note {n}")
                save(state_path("a"), state)

        threads = [threading.Thread(target=add_note, args=(n,)) for n in range(40)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert sum(e["text"].startswith("note ") for e in load(state_path("a"))["log"]) == 40
        assert cli("task", "retry", "2", "--note", "x") == 1 and cli("task", "start", "2") == 0
        assert cli("watch", "--stuck", "0") == 3
        assert cli("task", "retry", "2", "--note", "agent hung") == 0 and "#2 ready" in tell(["status"])
        assert cli("task", "drop", "2", "--note", "not needed") == 0 and cli("done") == 0
        with contextlib.redirect_stdout(io.StringIO()):
            watch(state_path("a"), 1)
        server.shutdown()
        server.server_close()

        state_path("a").write_text("{broken", encoding="utf-8")
        assert hook(stop) is None
        with contextlib.redirect_stderr(io.StringIO()):
            for odd in ([], None, {**stop, "session_id": 5}, {**stop, "background_tasks": ["x"]}):
                assert hook(odd) is None
            for text in ("[1]", '{"status": "open", "goal": "g"}'):
                state_path("a").write_text(text, encoding="utf-8")
                assert hook(stop) is None

        late = f'"{sys.executable}" "{Path(__file__).resolve()}" --session a task add late --est 1'
        assert cli("start", "g", "--check", late) == 0
        assert cli("done") == 1 and load(state_path("a"))["status"] == "open"
    print("selftest ok")


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--session")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("goal")
    s.add_argument("--check", action="append", required=True)
    s.add_argument("--max-rounds", type=int, default=MAX_ROUNDS)
    s.add_argument("--hold", action="store_true")
    a = sub.add_parser("assume")
    a.add_argument("choice")
    a.add_argument("--why", required=True)
    task = sub.add_parser("task").add_subparsers(dest="action", required=True)
    add = task.add_parser("add")
    add.add_argument("title")
    add.add_argument("--est", type=float, required=True, metavar="MIN")
    add.add_argument("--after", type=int, action="append", default=[])
    for name in ("start", "note", "finish", "drop", "retry"):
        t = task.add_parser(name)
        t.add_argument("id", type=int)
        if name == "start":
            t.add_argument("--by", default="")
        else:
            t.add_argument("note" if name == "note" else "--note", **({} if name == "note" else {"required": True}))
    for name in ("summary", "watch"):
        s = sub.add_parser(name)
        s.add_argument("--every", type=float, default=EVERY)
        if name == "watch":
            s.add_argument("--stuck", type=float, default=STUCK)
    sub.add_parser("owner").add_argument("item")
    sub.add_parser("stop").add_argument("why")
    for name in ("status", "wait", "done", "hook"):
        sub.add_parser(name)
    return p.parse_args(argv)


def main(argv):
    if "--selftest" in argv:
        return selftest()
    args = parse(argv)
    if args.cmd == "hook":
        try:
            payload = json.load(sys.stdin)
        except ValueError:
            return 0
        out = hook(payload)
        if out:
            print(json.dumps(out))
        return 0
    return command(args, state_path(args.session))


def command(args, path):
    state = load(path)
    if args.cmd == "start":
        if is_open(state):
            print(f"already open: {state['goal']} (close it with done or stop)", file=sys.stderr)
            return 1
    elif not state or (args.cmd not in ("status", "summary") and not is_open(state)):
        print("no open goal in this session", file=sys.stderr)
        return 1
    if args.cmd == "stop" and state.get("hold"):
        print("this goal was started with --hold: it ends when its checks pass, so go on with the work", file=sys.stderr)
        return 1
    if args.cmd == "status":
        print(report(state))
        return 0
    if args.cmd == "watch":
        return watch(path, args.every, args.stuck)
    if args.cmd == "summary":
        post_summary(path, args.every)
        return 0
    if args.cmd == "start" and state and state.get("outbox"):
        sync(path, BOARD_CLOSING_BUDGET)
    failed = run_checks(state) if args.cmd == "done" else []
    error = None
    with locked(path):
        if args.cmd == "start":
            state = {"goal": args.goal, "checks": args.check, "cwd": os.getcwd(), "status": "open", "rounds": 0,
                     "max_rounds": args.max_rounds, "hold": args.hold, "started": time.time(), "tasks": [], "log": [],
                     "assumed": [], "owner": [], "failed": [], "outbox": [], "remote": {}}
            queue(state, "create", 0, f"Run: {args.goal}")
        else:
            state = load(path)
        if args.cmd == "task":
            error = change_task(state, args)
        elif args.cmd == "assume":
            state["assumed"].append({"choice": args.choice, "why": args.why})
            log(state, f"decided: {args.choice} ({args.why})")
        elif args.cmd == "owner":
            state["owner"].append(args.item)
            log(state, f"for the owner: {args.item}")
        elif args.cmd == "wait":
            state["waiting"] = True
        elif args.cmd == "stop":
            state.update(status="stopped", why=args.why)
        elif args.cmd == "done":
            failed += open_tasks(state)
            for line in open_tasks(state):
                print(f"FAIL {line}")
            state.update(failed=failed, status="open" if failed else "done")
        if not is_open(state):
            queue(state, "finish" if args.cmd == "done" else "drop", 0, summary(state))
        save(path, state)
    if error:
        print(error, file=sys.stderr)
        return 1
    if args.cmd != "task":
        print(report(state))
    sync(path, BOARD_BUDGET if is_open(state) else BOARD_CLOSING_BUDGET)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
