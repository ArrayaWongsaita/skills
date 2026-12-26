"""Ask Claude, through `claude -p` with read-only tools, and check who answered."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from snapshot import SECRET_FILES

TOOLS = ("Read", "Grep", "Glob")
# Listed by Claude Code itself: the first carries the answer, the second does nothing.
HARMLESS = {*TOOLS, "StructuredOutput", "DeferredToolPlaceholder"}
KEEP = {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"}
SETTINGS = {"permissions": {"deny": [f"Read(**/{name})" for name in SECRET_FILES]}}
SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["go", "change", "stop"]},
        "points": {
            "type": "array",
            "maxItems": 5,
            "items": {
                "type": "object",
                "properties": {
                    "problem": {"type": "string"},
                    "check": {"type": "string"},
                    "file": {"type": "string"},
                    "line": {"type": "integer"},
                },
                "required": ["problem", "check"],
            },
        },
    },
    "required": ["verdict", "points"],
}


@dataclass(frozen=True)
class Answer:
    status: str  # "done", "failed" or "timeout"
    exit: int
    cause: str = ""
    verdict: str = ""
    points: tuple[dict, ...] = ()
    model: str = ""
    tokens: dict = field(default_factory=dict)
    cost: float = 0.0
    seconds: float = 0.0
    note: str = ""


def clean_env(environ: Mapping[str, str]) -> dict[str, str]:
    """Without the variables that charge an API key, name another provider, or belong to an outer Claude Code."""
    return {name: value for name, value in environ.items()
            if name in KEEP or not name.startswith(("ANTHROPIC_", "CLAUDE"))}


def command(claude: str, model: str, effort: str) -> list[str]:
    return [claude, "-p", "--restricted", "--strict-mcp-config", "--tools", ",".join(TOOLS),
            "--settings", json.dumps(SETTINGS), "--permission-prompts", "none", "--no-session-persistence",
            "--output-format", "stream-json", "--verbose", "--json-schema", json.dumps(SCHEMA),
            "--model", model, "--effort", effort]


def _events(output: str) -> list[dict]:
    found = []
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            found.append(event)
    return found


def _is_wanted(model: str, wanted: str) -> bool:
    if wanted.startswith("claude-"):
        return model == wanted
    return model.startswith("claude-") and wanted in model


def _limit_note(events: list[dict]) -> str:
    for event in events:
        info = event.get("rate_limit_info") or {}
        if event.get("type") == "rate_limit_event" and info.get("status") not in (None, "allowed"):
            used = info.get("utilization")
            note = "a limit of the Claude plan is nearly used up"
            if isinstance(used, (int, float)):
                note += f" ({used * 100 if used <= 1 else used:.0f}% used)"
            if isinstance(info.get("resetsAt"), (int, float)):
                note += f", resets {datetime.fromtimestamp(info['resetsAt']):%Y-%m-%d %H:%M}"
            return note
    return ""


def _error_cause(text: str) -> str:
    low = text.lower()
    if "hit your" in low and "limit" in low:
        return "usage-limit"
    if "not logged in" in low or "/login" in low or "authenticat" in low:
        return "not-logged-in"
    return "no-answer"


def _judge(output: str, errors: str, code: int, wanted: str, seconds: float) -> Answer:
    events = _events(output)
    note = _limit_note(events)

    def failed(cause: str, why: str) -> Answer:
        return Answer("failed", code or 1, cause, seconds=seconds, note=" ".join(why.split())[:300])

    tools = {tool for e in events if e.get("subtype") == "init" for tool in e.get("tools") or []}
    if tools - HARMLESS:
        return failed("wrong-tools", "Claude had other tools: " + ", ".join(sorted(tools - HARMLESS)))
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if result is None:
        why = errors.strip() or output.strip()
        return failed(_error_cause(why), why)
    if result.get("is_error"):
        why = str(result.get("result") or result.get("errors") or result.get("subtype") or "")
        return failed(_error_cause(why), why)
    models = {str((e.get("message") or {}).get("model")) for e in events if e.get("type") == "assistant"}
    if not models or not all(_is_wanted(model, wanted) for model in models):
        return failed("wrong-model", f"asked for {wanted}, answered by {', '.join(sorted(models)) or 'nobody named'}")
    data = result.get("structured_output")
    if not isinstance(data, dict) or data.get("verdict") not in SCHEMA["properties"]["verdict"]["enum"]:
        return failed("no-answer", "the answer holds no verdict")
    points = tuple(p for p in data.get("points") or [] if isinstance(p, dict))[:5]
    return Answer("done", 0, verdict=data["verdict"], points=points, model=", ".join(sorted(models)),
                  tokens=result.get("usage") or {}, cost=float(result.get("total_cost_usd") or 0),
                  seconds=seconds, note=note)


def _stop(process: subprocess.Popen) -> None:
    for signum in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, signum)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            continue


def ask(text: str, folder: Path, model: str, effort: str, claude: str = "claude", timeout: float = 540,
        environ: Mapping[str, str] = os.environ) -> Answer:
    started = time.monotonic()
    try:
        process = subprocess.Popen(command(claude, model, effort), cwd=folder, env=clean_env(environ),
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, encoding="utf-8", errors="replace", start_new_session=True)
    except OSError as error:
        return Answer("failed", 127, "claude-not-found", note=str(error))
    try:
        output, errors = process.communicate(text, timeout=timeout)
    except subprocess.TimeoutExpired:
        _stop(process)
        return Answer("timeout", 124, seconds=time.monotonic() - started, note=f"stopped after {timeout:.0f} seconds")
    except BaseException:
        _stop(process)  # we are being stopped: Claude must not go on alone
        raise
    return _judge(output, errors, process.returncode, model, time.monotonic() - started)
