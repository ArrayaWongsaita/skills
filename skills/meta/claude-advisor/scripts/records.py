"""The settings file, and the record of what a session asked."""
from __future__ import annotations

import json
import re
import time
import tomllib
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

from history import Limits

TIERS = {"quick": ("opus", "medium"), "standard": ("opus", "high"), "deep": ("opus", "xhigh")}


class ConfigError(Exception):
    """The settings file holds a mistake; the message names it."""


@dataclass(frozen=True)
class Config:
    tiers: dict[str, tuple[str, str]] = field(default_factory=lambda: dict(TIERS))
    max_calls: int = 5
    max_deep: int = 1
    skip_lines: int = 10
    deep_paths: tuple[str, ...] = ()
    limits: Limits = Limits()
    diff: int = 60_000


DEFAULT_TEXT = """\
# Settings of claude-advisor. A line you delete falls back to its default.
max_calls = 5      # consults in one session
max_deep = 1       # of these, at the tier `deep`
skip_lines = 10    # after a `go`, a smaller edit is not reviewed again
deep_paths = []    # folder or file names that get the tier `deep`, such as ["auth", "migrations"]

[tiers.quick]
model = "opus"
effort = "medium"

[tiers.standard]
model = "opus"
effort = "high"

[tiers.deep]
model = "opus"
effort = "xhigh"

[sizes]            # in characters
call_in = 800
call_out = 1500
history = 120000
user = 10000
diff = 60000
"""


def _number(name: str, value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ConfigError(f"{name} must be a whole number")
    return value


def _table(name: str, value: object) -> dict:
    if not isinstance(value, dict):
        raise ConfigError(f"{name} must be a table")
    return value


def load_config(path: Path) -> Config:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Config()
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ConfigError(f"{path}: {error}") from error
    config = Config()
    for key, value in data.items():
        if key in ("max_calls", "max_deep", "skip_lines"):
            config = replace(config, **{key: _number(key, value)})
        elif key == "deep_paths":
            if not isinstance(value, list) or not all(isinstance(name, str) and name.strip("/") for name in value):
                raise ConfigError("deep_paths must be a list of names")
            config = replace(config, deep_paths=tuple(value))
        elif key == "tiers":
            for tier, settings in _table(key, value).items():
                if tier not in TIERS:
                    raise ConfigError(f"unknown tier: {tier}")
                pair = dict(zip(("model", "effort"), config.tiers[tier]))
                for name, text in _table(tier, settings).items():
                    if name not in pair or not isinstance(text, str) or not text:
                        raise ConfigError(f"tiers.{tier}: unknown or wrong setting: {name}")
                    pair[name] = text
                config.tiers[tier] = (pair["model"], pair["effort"])
        elif key == "sizes":
            for name, size in _table(key, value).items():
                if name == "diff":
                    config = replace(config, diff=_number(name, size))
                elif name in {f.name for f in fields(Limits)}:
                    config = replace(config, limits=replace(config.limits, **{name: _number(name, size)}))
                else:
                    raise ConfigError(f"unknown size: {name}")
        else:
            raise ConfigError(f"unknown setting: {key}")
    return config


def write_default_config(path: Path) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "x", encoding="utf-8") as file:
            file.write(DEFAULT_TEXT)
    except FileExistsError:
        return False
    return True


class Records:
    """`<root>/<session>/log.jsonl`, one JSON object for each event, and the advice beside it."""

    def __init__(self, root: Path, session_id: str) -> None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", session_id):
            raise ValueError(f"not a session id: {session_id!r}")
        self.folder = root / session_id
        self.log = self.folder / "log.jsonl"

    def add(self, kind: str, **values: object) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"kind": kind, "at": int(time.time() * 1000), **values}, ensure_ascii=False)
        # A leading line break keeps this record whole when a kill cut the one before it.
        with open(self.log, "a", encoding="utf-8") as log:
            log.write(f"\n{line}\n")

    def all(self) -> list[dict]:
        try:
            lines = self.log.read_text(encoding="utf-8", errors="replace").splitlines()
        except FileNotFoundError:
            return []
        found = []
        for line in lines:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict) and "kind" in record and "at" in record:
                found.append(record)
        return found

    def save_advice(self, text: str) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f"{len(list(self.folder.glob('*.md'))) + 1:03}.md"
        path.write_text(text, encoding="utf-8")
        return path
