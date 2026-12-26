"""Mask secrets in a session's steps, before anything is cut or packed: a half key has no shape to find."""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import replace
from fnmatch import fnmatch

from history import Step
from secrets_scan import scrub
from snapshot import SECRET_FILES

PATH_KEYS = ("path", "filePath", "file_path", "filename")
LEFT_OUT = "[REDACTED:secret-file]"


def is_secret_file(path: str) -> bool:
    name = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return any(fnmatch(name, pattern) for pattern in SECRET_FILES)


def _mask(value: object, environ: Mapping[str, str], key: str = "") -> object:
    if isinstance(value, dict):
        return {name: _mask(item, environ, name) for name, item in value.items()}
    if isinstance(value, list):
        return [_mask(item, environ, key) for item in value]
    if not isinstance(value, str):
        return value
    # With its name in front, a bare value such as {"password": "..."} can be recognised.
    named = scrub(f"{key}={value}", environ)[0]
    return named[len(key) + 1:] if named.startswith(f"{key}=") else scrub(value, environ)[0]


def _hide(value: object, key: str = "") -> object:
    if isinstance(value, dict):
        return {name: _hide(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [_hide(item, key) for item in value]
    return LEFT_OUT if isinstance(value, str) and key not in PATH_KEYS else value


def mask_step(step: Step, environ: Mapping[str, str]) -> Step:
    text, output = scrub(step.text, environ)[0], scrub(step.output, environ)[0]
    try:
        data = json.loads(step.input)
    except ValueError:
        return replace(step, text=text, input=scrub(step.input, environ)[0], output=output)
    if isinstance(data, dict) and any(is_secret_file(str(data.get(key) or "")) for key in PATH_KEYS):
        data, output = _hide(data), LEFT_OUT if output else ""
    return replace(step, text=text, output=output, input=json.dumps(_mask(data, environ), ensure_ascii=False))
