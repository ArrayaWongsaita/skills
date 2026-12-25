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
with SIGTERM or SIGINT. The causes of a failure are in EXIT_CAUSES and MESSAGE_CAUSES, plus `no-result` when cmd exits 0
without a result line.

cmd runs shell commands in process groups of their own, so on a timeout or a cancel the script stops the whole process
tree. A server that the worker left running does not hold up a turn that ends by itself, and is not stopped then.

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
from pathlib import Path

DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash"
DEFAULT_EFFORT = "max"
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
    with log.open("a", encoding="utf-8") as sink:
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
            os.utime(self.log)  # the log's age says whether the worker is alive, also while the model only thinks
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


def descendants(roots: set[int]) -> set[int]:
    """Every process started, directly or not, by one of `roots`; empty when `ps` cannot be run."""
    try:
        listed = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout
    except OSError:
        return set()
    children: dict[int, list[int]] = {}
    for line in listed.splitlines():
        pid, parent = map(int, line.split())
        children.setdefault(parent, []).append(pid)
    found: set[int] = set()
    waiting = list(roots)
    while waiting:
        new = set(children.get(waiting.pop(), [])) - found - roots
        found |= new
        waiting += new
    return found


def send(pids: set[int], sig: int) -> set[int]:
    """Send `sig` (0 only asks) to each process and return those that are still there."""
    there = set()
    for pid in pids:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.kill(pid, sig)
            there.add(pid)
    return there


def stop(proc: subprocess.Popen) -> None:
    """End cmd and everything it started. The tree is listed first: a process loses its parent when that one dies."""
    tree = {proc.pid} | descendants({proc.pid})
    left = send(tree, signal.SIGTERM)
    deadline = time.monotonic() + TERM_SECONDS
    while left and time.monotonic() < deadline:
        time.sleep(0.05)
        proc.poll()  # reap cmd, or it would count as still there
        left = send(left, 0)
    if left:
        send(left | descendants(left), signal.SIGKILL)
    proc.wait()


def write_status(path: Path, line: str) -> None:
    """Write `line` to `path` so that a reader never sees a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".tmp")
    partial.write_text(line + "\n", encoding="utf-8")
    os.replace(partial, path)


@contextlib.contextmanager
def cancel_flag():
    """Collect SIGTERM and SIGINT in a list instead of dying, so the turn can stop cmd and write its status."""
    received: list[int] = []
    previous = {sig: signal.signal(sig, lambda signum, frame: received.append(signum)) for sig in (signal.SIGTERM, signal.SIGINT)}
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
    prompt_file(log).write_text(args.message, encoding="utf-8")

    started = time.monotonic()
    ended: tuple[str, int, str | None] | None = None
    with cancel_flag() as cancelled:
        # Files, not pipes: a server the worker leaves behind would hold a pipe open and keep this script waiting.
        with prompt_file(log).open("rb") as prompt, events_file(log).open("wb") as out, log.open("ab") as err:
            proc = subprocess.Popen(command(args), cwd=project, env={**os.environ, "PWD": str(project)}, stdin=prompt, stdout=out, stderr=err, start_new_session=True)
        events = Events(log)
        while (code := proc.poll()) is None and ended is None:
            if cancelled:
                ended = "cancelled", 4, None
            elif time.monotonic() - started > args.timeout:
                ended = "timeout", 2, None
            else:
                events.read()
                time.sleep(POLL_SECONDS)
        if ended:
            stop(proc)
        events.read(last=True)

    text = log.read_text(encoding="utf-8", errors="replace")
    printed = "\n".join(line for line in text.splitlines() if not line.startswith("[tool] "))
    status, exit_code, cause = ended or classify(code, events.result, printed)
    answer, error = events.result.get("finalText"), events.result.get("error")
    if answer:
        append(log, f"\n{answer}")
    if error and str(error) not in printed:  # cmd usually prints it on stderr too
        append(log, f"\n{error}")
    summary = f"status={status} exit={exit_code}{f' cause={cause}' if cause else ''}{f' session={events.session}' if events.session else ''} log={log}"
    append(log, f"[cmd_turn] {summary}")
    if status_file:
        write_status(status_file, summary)
    print(summary)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
