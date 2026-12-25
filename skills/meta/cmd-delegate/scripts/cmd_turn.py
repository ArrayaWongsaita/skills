#!/usr/bin/env python3
"""Run one headless `cmd` (Command Code CLI) turn and report how it ended.

    cmd_turn.py --out LOG [--dir PROJECT] [--resume SESSION_ID] [--model ID] [--effort LEVEL] [--max-turns N]
                [--timeout 3600] [--status-file FILE] [--detach] [--cmd PATH] MESSAGE

It runs `cmd -p --yolo` in PROJECT, by default with `deepseek/deepseek-v4.1-flash` (DeepSeek V4.1 Flash) at effort
`max`. cmd chooses the session id; the script prints it as `session=<id>`. Pass it back as `--resume <id>`. The model
and the effort are sent on every turn, new or resumed.

Files: `<log>.prompt` is the message, which cmd reads on stdin. `<log>.events.jsonl` is what cmd prints: one JSON event
per line, then a result line with the token usage. `<log>` has cmd's own messages, one line per tool call, the answer
and the status line. Its time moves on whenever an event arrives, so its age tells a slow worker from a stalled one.

It prints one line, `status=<done|failed|timeout|cancelled> exit=<code> [cause=<cause>] [session=<id>] log=<path>`, and
exits 0 when cmd finished, 1 when it failed, 2 on a timeout, 3 when it could not start, 4 when the turn was cancelled
with SIGTERM, SIGINT or SIGHUP. The causes of a failure are in EXIT_CAUSES and MESSAGE_CAUSES, plus `no-result` when cmd
exits 0 without a result line, `not-started` when the system cannot run cmd, and `script-error` when this script itself
broke: cmd is stopped then too, and the traceback is on stderr.

cmd runs shell commands in process groups of their own, so on a timeout or a cancel the script stops the whole process
tree. A job that a shell started with "&" leaves the tree when that shell ends. It is found by CMD_TURN_ID, which cmd
gets in its environment and passes on, and the rest of its process group with it. macOS hides the environment of its own
programs, such as `sleep` and `sh`, so a job made only of those can go on. A server that the worker left running does
not hold up a turn that ends by itself, and is not stopped then.

With `--status-file` the same line is also written to FILE when the turn ends, in one atomic step, so a reader sees
either no file or the whole line. A file left by an earlier turn is removed when the turn starts.

With `--detach` (which needs `--status-file`) the script starts itself in a new session and returns at once. It prints
`started status-file=<path> log=<path> pid=<pid>` and exits 0, or exits 3 before starting anything when it cannot start.
The child's stderr goes to `<status-file>.err`. `kill -TERM <pid>` cancels the turn.
"""
import argparse
import contextlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash"
DEFAULT_EFFORT = "max"
MARK = "CMD_TURN_ID"  # in the environment of cmd and of everything it starts
POLL_SECONDS = 0.2
TERM_SECONDS = 5
TOOL_LINE_CHARS = 300
EXIT_CAUSES = {
    3: "not-logged-in", 4: "permission-denied", 5: "rate-limit", 6: "network", 7: "server-error",
    8: "max-turns", 9: "no-response", 10: "no-credits", 130: "interrupted",
}
MESSAGE_CAUSES = (
    ("model-unknown", re.compile(r"^(Error: )?unknown model\b", re.I | re.M)),
    ("effort-unknown", re.compile(r"^(Error: )?unknown effort\b", re.I | re.M)),
    ("session-unknown", re.compile(r"^(Error: )?no session .* found to resume", re.I | re.M)),
)


def prompt_file(log: Path) -> Path:
    return log.with_name(log.name + ".prompt")


def events_file(log: Path) -> Path:
    return log.with_name(log.name + ".events.jsonl")


def command(args: argparse.Namespace) -> list[str]:
    cmd = [
        args.cmd, "-p", "--yolo", "--skip-onboarding", "--no-auto-update", "--output-format", "json", "--verbose",
        "--model", args.model, "--effort", args.effort,
    ]
    if args.resume:
        cmd += ["--resume", args.resume]
    if args.max_turns is not None:
        cmd += ["--max-turns", str(args.max_turns)]
    return cmd


def append(log: Path, text: str) -> None:
    with log.open("a", encoding="utf-8", errors="replace") as sink:  # JSON can hold half an emoji, which UTF-8 cannot
        sink.write(text + "\n")


class Events:
    """Follows the events file while cmd writes it: keeps the session id and the result, and tells the log."""

    def __init__(self, log: Path):
        self.log = log
        self.source = events_file(log).open("rb")
        self.rest = b""
        self.session: str | None = None
        self.result: dict = {}

    def read(self, last: bool = False) -> None:
        """Take in what is new. A line without its end waits for the next call, unless this is the `last` one."""
        new = self.source.read()
        if new:
            self.log.touch()  # the log's age says whether the worker is alive, also while the model only thinks
        *lines, self.rest = (self.rest + new).split(b"\n")
        if last:
            lines.append(self.rest)
        for line in lines:
            try:
                data = json.loads(line)
            except ValueError:
                continue
            if isinstance(data, dict):
                self.take(data)

    def take(self, data: dict) -> None:
        if data.get("type") == "result":
            self.result = data
            self.session = data.get("sessionId") or self.session
            return
        event = data.get("event")
        if not isinstance(event, dict):
            return
        if event.get("type") == "run_start":
            self.session = event.get("sessionId") or self.session
        elif event.get("type") == "tool_queued":
            given = event.get("input")
            shown = given["command"] if isinstance(given, dict) and "command" in given else json.dumps(given, ensure_ascii=False)
            append(self.log, f"[tool] {event.get('toolName')}: {' '.join(str(shown).split())[:TOOL_LINE_CHARS]}")


def classify(code: int, result: dict, printed: str) -> tuple[str, int, str | None]:
    """(status, exit code, cause) from cmd's exit code, its result line and what it printed on stderr."""
    if code == 0 and result.get("subtype") == "success":
        return "done", 0, None
    if code == 0 and not result:
        return "failed", 1, "no-result"
    said = f"{printed}\n{result.get('error') or ''}"
    named = next((name for name, pattern in MESSAGE_CAUSES if pattern.search(said)), None)
    return "failed", 1, EXIT_CAUSES.get(code) or named


def marked(turn_id: str) -> set[int]:
    """The processes that have this turn's mark in their environment, as far as the system shows it."""
    needle = f"{MARK}={turn_id}"
    if Path("/proc/self/environ").exists():
        found = set()
        for environ in Path("/proc").glob("[0-9]*/environ"):
            with contextlib.suppress(OSError):
                if needle.encode() in environ.read_bytes():
                    found.add(int(environ.parent.name))
        return found
    listed = subprocess.run(["ps", "-axEww", "-o", "pid=,command="], capture_output=True, text=True, errors="replace").stdout
    return {int(line.split(None, 1)[0]) for line in listed.splitlines() if needle in line}


def family(roots: set[int], turn_id: str) -> set[int]:
    """`roots`, everything they started, everything marked, and the rest of their process groups."""
    try:
        listed = subprocess.run(["ps", "-axo", "pid=,ppid=,pgid="], capture_output=True, text=True).stdout
        found = roots | marked(turn_id)
    except OSError:  # no `ps` on this system
        return roots
    table = [tuple(map(int, line.split())) for line in listed.splitlines()]
    size = 0
    while size != len(found):
        size = len(found)
        groups = {group for pid, _, group in table if pid in found} - {os.getpgrp()}
        found |= {pid for pid, parent, group in table if parent in found or group in groups}
    return found - {os.getpid()}


def send(pids: set[int], sig: int) -> set[int]:
    """Send `sig` (0 only asks) to each process and return those that are still there."""
    there = set()
    for pid in pids:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.kill(pid, sig)
            there.add(pid)
    return there


def stop(proc: subprocess.Popen, turn_id: str) -> None:
    """End cmd and everything it started. They are listed first: a process loses its parent when that one dies."""
    left = send(family({proc.pid}, turn_id), signal.SIGTERM)
    deadline = time.monotonic() + TERM_SECONDS
    while left and time.monotonic() < deadline:
        time.sleep(0.05)
        proc.poll()  # reap cmd, or it would count as still there
        left = send(left, 0)
    send(family(left, turn_id), signal.SIGKILL)  # look again: something may have started after the first look
    proc.wait()


def write_status(path: Path, line: str) -> None:
    """Write `line` to `path` so that a reader never sees a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".tmp")
    partial.write_text(line + "\n", encoding="utf-8")
    os.replace(partial, path)


@contextlib.contextmanager
def cancel_flag():
    """Collect the signals that end a program in a list instead of dying, so the turn can stop cmd and write its status."""
    signals = [signal.SIGTERM, signal.SIGINT]
    if signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:  # under nohup a hangup must not end the turn
        signals.append(signal.SIGHUP)
    received: list[int] = []
    previous = {sig: signal.signal(sig, lambda signum, frame: received.append(signum)) for sig in signals}
    try:
        yield received
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def child_command(args: argparse.Namespace) -> list[str]:
    """The command that runs this script again, without `--detach`, as the detached child.

    Built from the parsed arguments, not from `sys.argv`: argparse accepts abbreviations such as `--det`."""
    cmd = [
        sys.executable, str(Path(__file__).resolve()),
        "--out", str(Path(args.out).resolve()), "--dir", str(Path(args.dir).resolve()), "--cmd", args.cmd,
        "--model", args.model, "--effort", args.effort, "--timeout", str(args.timeout),
        "--status-file", str(Path(args.status_file).resolve()),
    ]
    if args.resume:
        cmd += ["--resume", args.resume]
    if args.max_turns is not None:
        cmd += ["--max-turns", str(args.max_turns)]
    return cmd + ["--", args.message]


def detach(args: argparse.Namespace) -> int:
    if not args.status_file:
        print("error: --detach needs --status-file, the file the finished turn is reported in", file=sys.stderr)
        return 3
    status_path, log_path = Path(args.status_file).resolve(), Path(args.out).resolve()
    try:
        status_path.parent.mkdir(parents=True, exist_ok=True)
        status_path.unlink(missing_ok=True)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.touch()  # its age marks the start, even when the child dies before it writes anything
        crash = status_path.with_name(status_path.name + ".err").open("wb")
    except OSError as error:
        print(f"error: cannot create the log, the status folder or the crash file: {error}", file=sys.stderr)
        return 3
    with crash:
        child = subprocess.Popen(child_command(args), start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=crash)
    print(f"started status-file={status_path} log={log_path} pid={child.pid}")
    return 0


def run(args: argparse.Namespace, project: Path, events: Events, cancelled: list[int]) -> tuple[str, int, str | None]:
    """Run cmd to its end, or stop it, and return (status, exit code, cause). cmd never outlives this call."""
    log, turn_id = events.log, uuid.uuid4().hex
    env = {**os.environ, "PWD": str(project), MARK: turn_id}
    prompt_file(log).write_text(args.message, encoding="utf-8", errors="replace")
    # Files, not pipes: a server the worker leaves behind would hold a pipe open and keep this script waiting.
    with prompt_file(log).open("rb") as prompt, events_file(log).open("ab") as out, log.open("ab") as err:
        try:
            proc = subprocess.Popen(command(args), cwd=project, env=env, stdin=prompt, stdout=out, stderr=err, start_new_session=True)
        except OSError as error:
            print(f"error: cannot start {args.cmd}: {error}", file=sys.stderr)
            return "failed", 3, "not-started"
    started = time.monotonic()
    ended: tuple[str, int, str | None] | None = None
    try:
        while (code := proc.poll()) is None and ended is None:
            if cancelled:
                ended = "cancelled", 4, None
            elif time.monotonic() - started > args.timeout:
                ended = "timeout", 2, None
            else:
                events.read()
                time.sleep(POLL_SECONDS)
    finally:
        if proc.returncode is None:
            stop(proc, turn_id)
    events.read(last=True)

    text = log.read_text(encoding="utf-8", errors="replace")
    printed = "\n".join(line for line in text.splitlines() if not line.startswith("[tool] "))
    answer, error = events.result.get("finalText"), events.result.get("error")
    if answer:
        append(log, f"\n{answer}")
    if error and str(error) not in printed:  # cmd usually prints it on stderr too
        append(log, f"\n{error}")
    return ended or classify(code, events.result, printed)


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one headless cmd turn and report how it ended.")
    parser.add_argument("message", help="the message to send")
    parser.add_argument("--out", required=True, help="log file: cmd's messages, its tool calls and its answer")
    parser.add_argument("--dir", default=".", help="project folder to run in (default: the current one)")
    parser.add_argument("--resume", metavar="SESSION_ID", help="continue the session an earlier turn printed as session=<id>")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model id from `cmd --list-models` (default: %(default)s)")
    parser.add_argument("--effort", default=DEFAULT_EFFORT, help="reasoning effort; the default model takes off, low, high, max (default: %(default)s)")
    parser.add_argument("--max-turns", type=int, help="stop after this many turns (cmd's own default is 100)")
    parser.add_argument("--timeout", type=float, default=3600, help="seconds before the turn is stopped as a timeout")
    parser.add_argument("--status-file", help="also write the final status line to this file when the turn ends")
    parser.add_argument("--detach", action="store_true", help="start the turn in the background and return at once; needs --status-file")
    parser.add_argument("--cmd", default="cmd", help="the cmd binary")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    project = Path(args.dir).resolve()
    if not project.is_dir():
        print(f"error: project folder not found: {args.dir}", file=sys.stderr)
        return 3
    if not args.message.strip():
        print("error: the message is empty", file=sys.stderr)
        return 3
    binary = args.cmd if os.sep in args.cmd else shutil.which(args.cmd)
    if not binary or not os.access(binary, os.X_OK):
        print(f"error: cmd not found: {args.cmd}", file=sys.stderr)
        return 3
    args.cmd = str(Path(binary).absolute())
    if args.detach:
        return detach(args)
    log = Path(args.out)
    status_file = Path(args.status_file) if args.status_file else None
    if status_file:
        status_file.unlink(missing_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_bytes(b"")
    events_file(log).write_bytes(b"")  # events left by an earlier turn must not be read as this one's
    events = Events(log)
    with cancel_flag() as cancelled:
        try:
            status, exit_code, cause = run(args, project, events, cancelled)
        except Exception:  # whatever broke, the reader of the status file must get an answer
            traceback.print_exc()
            status, exit_code, cause = "failed", 1, "script-error"
        summary = f"status={status} exit={exit_code}{f' cause={cause}' if cause else ''}{f' session={events.session}' if events.session else ''} log={log}"
        with contextlib.suppress(OSError):
            append(log, f"[cmd_turn] {summary}")
        if status_file:
            write_status(status_file, summary)
    print(summary)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
