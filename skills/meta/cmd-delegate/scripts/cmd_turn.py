#!/usr/bin/env python3
"""Run one headless `cmd` (Command Code CLI) turn and report how it ended."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash"
DEFAULT_EFFORT = "max"
POLL_SECONDS = 0.2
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


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one headless cmd turn and report how it ended.")
    parser.add_argument("message", help="the message to send")
    parser.add_argument("--out", required=True, help="log file: cmd's messages, its tool calls and its answer")
    parser.add_argument("--dir", default=".", help="project folder to run in (default: the current one)")
    parser.add_argument("--resume", metavar="SESSION_ID", help="continue the session an earlier turn printed as session=<id>")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model id from `cmd --list-models` (default: %(default)s)")
    parser.add_argument("--effort", default=DEFAULT_EFFORT, help="reasoning effort; the default model takes off, low, high, max (default: %(default)s)")
    parser.add_argument("--max-turns", type=int, help="stop after this many turns (cmd's own default is 100)")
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
    log = Path(args.out)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_bytes(b"")
    prompt_file(log).write_text(args.message, encoding="utf-8")

    # Files, not pipes: a server the worker leaves behind would hold a pipe open and keep this script waiting.
    with prompt_file(log).open("rb") as prompt, events_file(log).open("wb") as out, log.open("ab") as err:
        proc = subprocess.Popen(command(args), cwd=project, env={**os.environ, "PWD": str(project)}, stdin=prompt, stdout=out, stderr=err, start_new_session=True)
    events = Events(log)
    while (code := proc.poll()) is None:
        events.read()
        time.sleep(POLL_SECONDS)
    events.read(last=True)

    text = log.read_text(encoding="utf-8", errors="replace")
    printed = "\n".join(line for line in text.splitlines() if not line.startswith("[tool] "))
    status, exit_code, cause = classify(code, events.result, printed)
    answer, error = events.result.get("finalText"), events.result.get("error")
    if answer:
        append(log, f"\n{answer}")
    if error and str(error) not in printed:  # cmd usually prints it on stderr too
        append(log, f"\n{error}")
    summary = f"status={status} exit={exit_code}{f' cause={cause}' if cause else ''}{f' session={events.session}' if events.session else ''} log={log}"
    append(log, f"[cmd_turn] {summary}")
    print(summary)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
