"""Read a Vibe session from the folder it saves under `~/.vibe/logs/session/unified/`.

Vibe moves old entries out of `journal/` into `chunks/`; the current generation's manifest lists the chunks.
What came later is in the journal, as entries added or replaced.
"""
from __future__ import annotations

import json
from pathlib import Path

from history import HistoryError, Session, Step
from read_cmd import json_lines


def files(home: Path) -> list[Path]:
    return [path.parent for path in (home / "logs" / "session" / "unified").glob("*/meta.json")]


def _meta(folder: Path) -> dict:
    try:
        return json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise HistoryError(f"meta.json of session {folder.name} cannot be read") from error


def folder_of(folder: Path) -> str:
    return str((_meta(folder).get("environment") or {}).get("working_directory") or "")


def _entries(folder: Path) -> list[dict]:
    entries: dict[str, dict] = {}

    def put(entry: object) -> None:
        if isinstance(entry, dict) and entry.get("id"):
            entries[entry["id"]] = entry

    # A new session has a journal before it has a generation.
    if (folder / "CURRENT").exists():
        try:
            generation = json.loads((folder / "CURRENT").read_text(encoding="utf-8"))["generation"]
            manifest = json.loads((folder / "generations" / generation / "manifest.json").read_text(encoding="utf-8"))
            for name in manifest["projection_state"]["chunks"]:
                for entry in json.loads((folder / "chunks" / f"{name}.json").read_text(encoding="utf-8")):
                    put(entry)
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise HistoryError(f"session {folder.name} is not saved the way this skill knows: {error}") from error
    for journal in sorted((folder / "journal").glob("*.jsonl")):
        for record in json_lines(journal):
            if record.get("type") == "projection_delta":
                for change in (record.get("payload") or {}).get("delta") or []:
                    put(change.get("entry"))
    return sorted(entries.values(), key=lambda entry: entry.get("createdAt") or 0)


def _output(state: dict) -> str:
    output = state.get("output")
    if not isinstance(output, dict):
        return str(state.get("outputText") or state.get("error") or "")
    data = output.get("structured_content")
    text = "\n".join(str(p.get("text", "")) for p in output.get("content") or [] if isinstance(p, dict))
    if not isinstance(data, dict):
        return text
    if "returncode" not in data:
        return text or json.dumps(data, ensure_ascii=False)
    printed = "\n".join(str(data[name]).rstrip("\n") for name in ("stdout", "stderr") if data.get(name))
    return f"ERROR: exit {data['returncode']}\n{printed}" if data["returncode"] else printed


def read(folder: Path) -> Session:
    steps = []
    for entry in _entries(folder):
        at = int(entry.get("createdAt") or 0)
        if entry.get("type") == "message":
            text = "\n".join(str(p.get("text", "")) for p in entry.get("content") or [] if isinstance(p, dict))
            steps.append(Step("user" if entry.get("role") == "user" else "text", at=at, text=text))
        elif entry.get("type") == "effect":
            detail = entry.get("detail") or {}
            steps.append(Step("call", at=at, name=str(detail.get("toolName") or "").removeprefix("file_system."),
                              input=json.dumps(detail.get("input") or {}, ensure_ascii=False),
                              output=_output(entry.get("state") or {})))
    meta = _meta(folder)
    return Session(id=str(meta.get("session_id") or folder.name), steps=tuple(steps),
                   started_by_agent=bool(meta.get("parent_session_id")))
