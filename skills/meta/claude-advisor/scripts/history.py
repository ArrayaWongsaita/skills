"""A session's history, the same for every program, and how it is shortened for the advisor."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

LINE_INPUT = 120


class HistoryError(Exception):
    """The session's history cannot be read."""


@dataclass(frozen=True)
class Step:
    kind: str  # "user", "text" or "call"
    at: int  # milliseconds since the epoch
    text: str = ""
    name: str = ""
    input: str = ""
    output: str = ""
    skills: tuple[str, ...] = ()  # the skills a user message loaded


@dataclass(frozen=True)
class Session:
    id: str
    steps: tuple[Step, ...]
    started_by_agent: bool


@dataclass(frozen=True)
class Limits:
    call_in: int = 800
    call_out: int = 1500
    history: int = 120_000
    user: int = 10_000


def cut_middle(text: str, limit: int) -> str:
    """Keep `limit` characters, from both ends, and say how many are missing."""
    if len(text) <= limit:
        return text
    head = (limit + 1) // 2
    tail = limit - head
    return f"{text[:head]}… {len(text) - limit} characters left out …{text[len(text) - tail:]}"


def _full(step: Step, limits: Limits) -> str:
    if step.kind == "user":
        return f"USER: {cut_middle(step.text, limits.user)}"
    if step.kind == "text":
        return f"AGENT: {cut_middle(step.text, limits.user)}"
    return (f"CALL {step.name} {cut_middle(step.input, limits.call_in)}\n"
            f"RESULT: {cut_middle(step.output, limits.call_out)}")


def _line(step: Step, limits: Limits) -> str:
    """The short form. A user message has none: it is always shown."""
    if step.kind == "user":
        return _full(step, limits)
    if step.kind == "text":
        return "AGENT: " + cut_middle(" ".join(step.text.split()), LINE_INPUT)
    failed = " -> error" if step.output.startswith("ERROR:") else ""
    return f"CALL {step.name} {cut_middle(' '.join(step.input.split()), LINE_INPUT)}{failed}"


def render(steps: Sequence[Step], since: int, limits: Limits) -> str:
    """The history as text. Calls before `since` are one line each; then the oldest shrink until it fits."""
    shown = [_line(s, limits) if s.kind == "call" and s.at < since else _full(s, limits) for s in steps]
    size = sum(len(text) + 1 for text in shown)
    for i, step in enumerate(steps):
        if size <= limits.history:
            break
        short = _line(step, limits)
        if len(short) < len(shown[i]):
            size -= len(shown[i]) - len(short)
            shown[i] = short
    note = "[{} earlier steps left out]"
    room = limits.history - len(note) - 8
    dropped: set[int] = set()
    if size > limits.history:
        for i, step in enumerate(steps):
            if size <= room:
                break
            if step.kind != "user":
                size -= len(shown[i]) + 1
                dropped.add(i)
    kept = [text for i, text in enumerate(shown) if i not in dropped]
    if dropped:
        kept.insert(0, note.format(len(dropped)))
    return "\n".join(kept)
