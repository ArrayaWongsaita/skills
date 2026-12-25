#!/usr/bin/env python3
"""Run one headless `vibe` (Mistral Vibe CLI) turn and report how it ended.

    vibe_turn.py --out LOG [--dir PROJECT] [--resume SESSION_ID] [--model ALIAS] [--thinking LEVEL]
                 [--max-turns N] [--max-price USD] [--trust] [--timeout 3600] [--status-file FILE] [--detach]
                 [--vibe PATH] MESSAGE

A new turn runs `vibe -p` with the default model `deepseek-v4-1-flash-1017` (DeepSeek V4.1 Flash) at thinking `max`.
`--model` and `--thinking` replace those. vibe chooses the session id itself; the script reads it from vibe's export
and prints it as `session=<id>`. Pass it back as `--resume <id>` for a follow-up turn; vibe rejects `--model` and
`--thinking` on a resumed session, so the script does not send them then.

vibe ignores the project's AGENTS.md and .agents/ in a folder it does not trust, such as a new scratch copy. `--trust`
passes vibe's own `--trust`, which trusts the folder for this turn only.

The message goes to vibe in a file (`<log>.prompt`), so a message that starts with "-" or is very long is safe. vibe
writes its export (outcome, usage, cost, session journal) to `<log>.export/`.

It prints one line, `status=<done|failed|timeout|cancelled> exit=<code> [cause=<cause>] [session=<id>] log=<path>`, and exits
0 when vibe finished, 1 when it failed, 2 on a timeout, 3 when it could not start, 4 when the turn was cancelled with
SIGTERM (vibe and what it started are stopped first). A failed turn gets a `cause` when vibe's export names one:
`model-unknown` (the alias is not in `~/.vibe/config.toml` or the catalog: nothing was done), or `outcome-<name>` for any
other outcome vibe reports besides `finished`.

With `--status-file` the same line is also written to FILE when the turn ends, in one atomic step, so a reader sees
either no file or the whole line. A file left by an earlier turn is removed when the turn starts.

With `--detach` (which needs `--status-file`) the script starts itself in a new session and returns at once. It prints
`started status-file=<path> log=<path> pid=<pid>` and exits 0, or exits 3 before starting anything when the folder or
`vibe` is missing, or the log or the status file's folder cannot be created. The child's stderr goes to
`<status-file>.err`. `kill -TERM <pid>` cancels the turn.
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

DEFAULT_MODEL = "deepseek-v4-1-flash-1017"  # DeepSeek V4.1 Flash, the alias in ~/.vibe/config.toml
DEFAULT_THINKING = "max"
POLL_SECONDS = 0.2
TERM_SECONDS = 5
HARD_STOP_SECONDS = 30  # vibe's own --time-limit fires first; this is the backstop when it does not
CAUSES = (("model-unknown", re.compile(r"Unknown model", re.I)),)


def export_dir(log: Path) -> Path:
    return log.with_name(log.name + ".export")


def prompt_file(log: Path) -> Path:
    return log.with_name(log.name + ".prompt")


def command(args: argparse.Namespace, log: Path) -> list[str]:
    cmd = [
        args.vibe, "--workdir", str(Path(args.dir).resolve()), "--auto-approve", "--output", "text",
        "--prompt-file", str(prompt_file(log)), "--output-dir", str(export_dir(log)),
        "--time-limit", str(max(1, int(args.timeout))),
    ]
    if args.resume:
        cmd += ["--resume", args.resume]
    else:
        cmd += ["--model", args.model, "--thinking", args.thinking]
    if args.max_turns is not None:
        cmd += ["--max-turns", str(args.max_turns)]
    if args.max_price is not None:
        cmd += ["--max-price", str(args.max_price)]
    if args.trust:
        cmd.append("--trust")
    return cmd


def read_export(log: Path) -> dict:
    """vibe's export.json for this turn, or {} when vibe wrote none."""
    try:
        return json.loads((export_dir(log) / "export.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def classify(code: int, export: dict) -> tuple[str, int, str | None]:
    """(status, exit code, cause) from vibe's exit code and its export."""
    outcome = export.get("outcome")
    if outcome == "finished" or (outcome is None and code == 0):
        return "done", 0, None
    if outcome == "deadline" or (outcome is None and code == 3):
        return "timeout", 2, None
    message = ((export.get("error") or {}).get("message")) or ""
    cause = next((name for name, pattern in CAUSES if pattern.search(message)), None)
    if cause is None and outcome and outcome != "usage_error":
        cause = f"outcome-{outcome}"
    return "failed", 1, cause


def stop(proc: subprocess.Popen) -> None:
    """End vibe and everything it started: they share one process group."""
    for sig, wait in ((signal.SIGTERM, TERM_SECONDS), (signal.SIGKILL, TERM_SECONDS)):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            break
        except PermissionError:
            # macOS refuses a group whose leader is a zombie: signal vibe itself instead.
            try:
                proc.send_signal(sig)
            except ProcessLookupError:
                break
        try:
            proc.wait(timeout=wait)
            break
        except subprocess.TimeoutExpired:
            continue


def write_status(path: Path, line: str) -> None:
    """Write `line` to `path` so that a reader never sees a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".tmp")
    partial.write_text(line + "\n", encoding="utf-8")
    os.replace(partial, path)


@contextlib.contextmanager
def cancel_flag():
    """Collect SIGTERM in a list instead of dying, so the turn can stop vibe and write its status."""
    received: list[int] = []
    previous = signal.signal(signal.SIGTERM, lambda signum, frame: received.append(signum))
    try:
        yield received
    finally:
        signal.signal(signal.SIGTERM, previous)


def child_command(args: argparse.Namespace) -> list[str]:
    """The command that runs this script again, without `--detach`, as the detached child.

    Built from the parsed arguments, not from `sys.argv`: argparse accepts abbreviations such as `--det`."""
    cmd = [
        sys.executable, str(Path(__file__).resolve()),
        "--out", str(Path(args.out).resolve()), "--dir", str(Path(args.dir).resolve()),
        "--timeout", str(args.timeout), "--status-file", str(Path(args.status_file).resolve()), "--vibe", args.vibe,
    ]
    if args.resume:
        cmd += ["--resume", args.resume]
    else:
        cmd += ["--model", args.model, "--thinking", args.thinking]
    if args.max_turns is not None:
        cmd += ["--max-turns", str(args.max_turns)]
    if args.max_price is not None:
        cmd += ["--max-price", str(args.max_price)]
    if args.trust:
        cmd.append("--trust")
    return cmd + ["--", args.message]


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one headless vibe turn and report how it ended.")
    parser.add_argument("message", help="the message to send")
    parser.add_argument("--out", required=True, help="log file for everything vibe prints")
    parser.add_argument("--dir", default=".", help="project folder to run in (default: the current one)")
    parser.add_argument("--resume", metavar="SESSION_ID", help="continue the session an earlier turn printed as session=<id>; --model and --thinking then do not apply")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model alias from ~/.vibe/config.toml (default: %(default)s)")
    parser.add_argument("--thinking", default=DEFAULT_THINKING, help="thinking level: off, low, medium, high, xhigh, max (default: %(default)s)")
    parser.add_argument("--max-turns", type=int, help="stop after this many assistant turns")
    parser.add_argument("--max-price", type=float, help="stop once the run has cost this many dollars")
    parser.add_argument("--trust", action="store_true", help="trust the folder for this turn, so vibe reads its AGENTS.md and .agents/")
    parser.add_argument("--timeout", type=float, default=3600, help="seconds before the turn is stopped as a timeout")
    parser.add_argument("--status-file", help="also write the final status line to this file when the turn ends")
    parser.add_argument("--detach", action="store_true", help="start the turn in the background and return at once; needs --status-file")
    parser.add_argument("--vibe", default="vibe", help="the vibe binary")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    project = Path(args.dir)
    if not project.is_dir():
        print(f"error: project folder not found: {project}", file=sys.stderr)
        return 3
    binary = args.vibe if os.sep in args.vibe else shutil.which(args.vibe)
    if not binary or not os.access(binary, os.X_OK):
        print(f"error: vibe not found: {args.vibe}", file=sys.stderr)
        return 3
    args.vibe = binary
    if args.detach:
        if not args.status_file:
            print("error: --detach needs --status-file, the file the finished turn is reported in", file=sys.stderr)
            return 3
        status_path = Path(args.status_file).resolve()
        log_path = Path(args.out).resolve()
        try:
            status_path.unlink(missing_ok=True)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.touch()  # its age marks the start, even when the child dies before it writes anything
            status_path.parent.mkdir(parents=True, exist_ok=True)
            crash = status_path.with_name(status_path.name + ".err").open("wb")
        except OSError as error:
            print(f"error: cannot create the log, the status folder or the crash file: {error}", file=sys.stderr)
            return 3
        with crash:
            child = subprocess.Popen(child_command(args), start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=crash)
        print(f"started status-file={status_path} log={log_path} pid={child.pid}")
        return 0
    log = Path(args.out)
    log.parent.mkdir(parents=True, exist_ok=True)
    status_file = Path(args.status_file) if args.status_file else None
    if status_file:
        status_file.unlink(missing_ok=True)
    shutil.rmtree(export_dir(log), ignore_errors=True)  # an export left by an earlier turn must not be read as this one's
    prompt_file(log).write_text(args.message, encoding="utf-8")

    started = time.monotonic()
    with cancel_flag() as cancelled, log.open("wb") as sink:
        proc = subprocess.Popen(command(args, log), cwd=project, stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT, start_new_session=True)
        while True:
            if cancelled:
                stop(proc)
                status, exit_code, cause = "cancelled", 4, None
                break
            code = proc.poll()
            if code is not None:
                status, exit_code, cause = classify(code, read_export(log))
                break
            if time.monotonic() - started > args.timeout + HARD_STOP_SECONDS:
                stop(proc)
                status, exit_code, cause = "timeout", 2, None
                break
            time.sleep(POLL_SECONDS)

    session = read_export(log).get("session_id")
    summary = f"status={status} exit={exit_code}{f' cause={cause}' if cause else ''}{f' session={session}' if session else ''} log={log}"
    with log.open("ab") as sink:
        if status == "cancelled":
            sink.write(b"\n[vibe_turn] cancelled by vibe_turn: it received SIGTERM\n")
        sink.write(f"[vibe_turn] {summary}\n".encode())
    if status_file:
        write_status(status_file, summary)
    print(summary)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
