"""Read a Command Code session from the files it saves under `~/.commandcode/projects/`.

`<id>.jsonl` gets a step only after its tools have run, so in the first step of a turn the user's message is
not there yet. `<id>.checkpoints.jsonl` notes each turn when it starts, with the first 120 characters of the message.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from history import HistoryError, Session, Step

SIDECARS = (".prompts.jsonl", ".checkpoints.jsonl")


def json_lines(path: Path) -> Iterator[dict]:
    """The objects of a JSON Lines file. A line cut by a crash, or still being written, is left out."""
    with open(path, encoding="utf-8", errors="replace") as file:
        for line in file:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def _time(text: object) -> int:
    try:
        return int(datetime.fromisoformat(str(text)).timestamp() * 1000)
    except ValueError:
        return 0


def _text(content: object) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(str(p.get("text", "")) for p in content or [] if isinstance(p, dict) and p.get("type") == "text")


def files(home: Path) -> list[Path]:
    return [path for path in (home / ".commandcode" / "projects").glob("*/*.jsonl")
            if not path.name.endswith(SIDECARS)]


def named(home: Path, session_id: str) -> Path | None:
    """The session with this id. Before its first step is saved there is only the note of the turn."""
    for suffix in (".jsonl", ".checkpoints.jsonl"):
        for path in (home / ".commandcode" / "projects").glob(f"*/{session_id}{suffix}"):
            return path.with_name(f"{session_id}.jsonl")
    return None


def _turns(path: Path) -> list[tuple[int, str]]:
    """When each turn started, and how its message begins."""
    notes = path.with_name(f"{path.stem}.checkpoints.jsonl")
    if not notes.exists():
        return []
    return sorted((_time(note.get("createdAt")), str(note.get("prompt") or "")) for note in json_lines(notes))


def folder_of(path: Path) -> str:
    return str(next(json_lines(path), {}).get("cwd") or "")


def read(path: Path) -> Session:
    records = list(json_lines(path)) if path.exists() else []
    turns = _turns(path)
    messages = [(r, r["message"]) for r in records if r.get("type") == "message" and isinstance(r.get("message"), dict)]
    results = {}
    for _, message in messages:
        for part in message.get("content") or []:
            if isinstance(part, dict) and part.get("type") == "tool_result":
                failed = "ERROR: " if part.get("is_error") else ""
                results[part.get("tool_use_id")] = failed + _text(part.get("content"))
    steps = []
    for record, message in messages:
        at, content = _time(record.get("timestamp")), message.get("content") or []
        if message.get("role") == "user":
            if (message.get("meta") or {}).get("source") != "tool" and _text(content):
                # The file has the time of saving. With it, one message would look like two: noted, then saved.
                begun = [turn for turn in turns if turn[0] <= at]
                if begun:
                    at = begun[-1][0]
                    turns = turns[len(begun):]
                steps.append(Step("user", at=at, text=_text(content)))
            continue
        for part in content if isinstance(content, list) else [{"type": "text", "text": content}]:
            if part.get("type") == "text":
                steps.append(Step("text", at=at, text=str(part.get("text", ""))))
            elif part.get("type") == "tool_use":
                steps.append(Step("call", at=at, name=str(part.get("name", "")),
                                  input=json.dumps(part.get("input") or {}, ensure_ascii=False),
                                  output=results.get(part.get("id"), "")))
    steps += [Step("user", at=at, text=text) for at, text in turns if text]
    if not records and not steps:
        raise HistoryError(f"nothing to read in {path.name}")
    return Session(id=str((records[0].get("id") if records else "") or path.stem), steps=tuple(steps), started_by_agent=False)
