"""Read an OpenCode session through `opencode session export`."""
from __future__ import annotations

import json
import subprocess

from history import HistoryError, Session, Step


def _output(state: dict) -> str:
    if state.get("status") == "error":
        return "ERROR: " + str((state.get("error") or {}).get("message", ""))
    return "\n".join(part["text"] for part in state.get("content") or [] if isinstance(part.get("text"), str))


def _steps(message: dict) -> list[Step]:
    at = int((message.get("time") or {}).get("created", 0))
    if message.get("type") == "user":
        skills = tuple(str(skill.get("id", "")) for skill in message.get("skills") or [])
        return [Step("user", at=at, text=message.get("text") or "", skills=skills)]
    if message.get("type") != "assistant":
        return []
    steps = []
    for part in message.get("content") or []:
        if part.get("type") == "text":
            steps.append(Step("text", at=at, text=part.get("text") or ""))
        elif part.get("type") == "tool":
            state = part.get("state") or {}
            # A long message holds many calls: each has its own time.
            when = int((part.get("time") or {}).get("created", at))
            steps.append(Step("call", at=when, name=part.get("name") or "",
                              input=json.dumps(state.get("input") or {}, ensure_ascii=False), output=_output(state)))
    return steps


def read(session_id: str, opencode: str = "opencode") -> Session:
    try:
        run = subprocess.run([opencode, "session", "export", session_id], capture_output=True, timeout=60,
                             stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise HistoryError(f"opencode session export did not run: {error}") from error
    if run.returncode != 0:
        raise HistoryError(f"opencode session export ended with {run.returncode}")
    try:
        data = json.loads(run.stdout)
        info, messages = data["info"], data["messages"]
        steps = tuple(step for message in messages for step in _steps(message))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise HistoryError("opencode session export printed something unexpected") from error
    return Session(id=session_id, steps=steps, started_by_agent=bool(info.get("parentID")))
