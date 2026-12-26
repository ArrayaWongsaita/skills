"""Find the session this command runs in, for programs that do not name it.

`--on` prints a random word. The program saves that output in its own history, so the session that holds the
word is the one the user turned the advisor on in.
"""
from __future__ import annotations

import json
import secrets
from collections.abc import Mapping
from pathlib import Path

import read_cmd
import read_vibe
from history import HistoryError, Session

TURN_ON = "run `advise.py --on` first"


def _log(records_root: Path) -> Path:
    return records_root / "markers.jsonl"


def remember(records_root: Path, project: Path, start: dict) -> str:
    """Keep where the work stood, under a new word, and return the word."""
    marker = f"advisor-{secrets.token_hex(8)}"
    records_root.mkdir(parents=True, exist_ok=True)
    with open(_log(records_root), "a", encoding="utf-8") as file:
        file.write(json.dumps({"marker": marker, "project": str(project), "start": start}, ensure_ascii=False) + "\n")
    return marker


def _related(folder: str, project: Path) -> bool:
    if not folder:
        return False
    one, other = Path(folder).resolve(), project.resolve()
    return one == other or one in other.parents or other in one.parents


def _written(path: Path) -> float:
    """When a session was last written to: a file, or the journals of a folder."""
    try:
        if path.is_file():
            return path.stat().st_mtime
        return max((journal.stat().st_mtime for journal in (path / "journal").glob("*.jsonl")), default=0.0)
    except OSError:
        return 0.0


def _newest(reader, home: Path, project: Path) -> Path | None:
    for path in sorted(reader.files(home), key=_written, reverse=True):
        try:
            if _related(reader.folder_of(path), project):
                return path
        except (HistoryError, OSError):
            continue
    return None


def find(environ: Mapping[str, str], project: Path, records_root: Path) -> tuple[Session, dict]:
    """The newest session of this project, and the start kept under the word it holds."""
    in_vibe = bool(environ.get("VIBE_SESSION"))
    if in_vibe and environ.get("OPENCODE_SESSION_ID"):
        raise HistoryError("this agent was started by another agent")
    home = Path(environ.get("HOME") or Path.home())
    reader = read_vibe if in_vibe else read_cmd
    path = _newest(reader, Path(environ.get("VIBE_HOME") or home / ".vibe") if in_vibe else home, project)
    if path is None:
        raise HistoryError(f"no saved session for this project; {TURN_ON}")
    try:
        session = reader.read(path)
        markers = list(read_cmd.json_lines(_log(records_root))) if _log(records_root).exists() else []
    except OSError as error:
        raise HistoryError(str(error)) from error
    printed = (path.read_text(encoding="utf-8", errors="replace") if path.is_file()
               else "\n".join(step.output for step in session.steps))
    # Only the newest session counts: an older one that was turned on must not unlock this one.
    for record in reversed(markers):
        if record["marker"] in printed:
            return session, record["start"]
    raise HistoryError(f"the advisor is not on in this project's newest session; {TURN_ON}")

