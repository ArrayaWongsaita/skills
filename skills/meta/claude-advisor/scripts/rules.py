"""Every decision a rule can take: is the advisor on, is this consult allowed, and at which tier. No I/O."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from history import Session
from records import Config

SKILL = "claude-advisor"
POINTS = ("plan", "stuck", "done")


@dataclass(frozen=True)
class Decision:
    action: str  # "ask", "skip" or "refuse"
    tier: str = ""
    cause: str = ""


def turned_on(session: Session) -> bool:
    """Only a user's message counts, and never in a session that another agent started."""
    return not session.started_by_agent and any(
        step.kind == "user" and (SKILL in step.skills or SKILL in step.text) for step in session.steps)


def calls(records: Sequence[dict], point: str | None = None) -> list[dict]:
    """The consults that were answered. Only these count."""
    return [r for r in records
            if r["kind"] == "call" and r.get("status") == "done" and point in (None, r.get("point"))]


def limit_now(records: Sequence[dict], config: Config) -> int:
    return next((r["limit"] for r in reversed(records) if r["kind"] == "limit"), config.max_calls)


def _user_wrote_after(session: Session, at: int) -> bool:
    return any(step.kind == "user" and step.at > at for step in session.steps)


def may_raise(session: Session, records: Sequence[dict]) -> bool:
    """Free before the first consult; after it, one raise for each new message from the user."""
    asked = calls(records)
    if not asked:
        return True
    changes = [r["at"] for r in records if r["kind"] == "limit"]
    return _user_wrote_after(session, max([asked[0]["at"], *changes]))


def is_follow_up(point: str, session: Session, records: Sequence[dict]) -> bool:
    before = calls(records, point)
    if not before:
        return False
    last = before[-1]
    return last["verdict"] == "change" and not last.get("follow_up") and not _user_wrote_after(session, last["at"])


def _on_deep_path(changed: Sequence[str] | None, names: Sequence[str]) -> bool:
    return any(f"/{name.strip('/')}/" in f"/{path}/" for path in changed or () for name in names)


def decide(point: str, asked_tier: str | None, session: Session, records: Sequence[dict], config: Config,
           changed: Sequence[str] | None, lines: int | None) -> Decision:
    """`changed` and `lines` describe the diff since the last `done`; both are None without git."""
    limit = limit_now(records, config)
    if limit == 0:
        return Decision("refuse", cause="limit")
    follow_up = is_follow_up(point, session, records)
    deep_path = point == "done" and _on_deep_path(changed, config.deep_paths)
    reviews = calls(records, "done")
    if (point == "done" and reviews and reviews[-1]["verdict"] == "go" and lines is not None
            and lines < config.skip_lines and not deep_path and not asked_tier):
        return Decision("skip")
    left = limit - len(calls(records))
    if left < (1 if point == "done" else 2):
        return Decision("refuse", cause="limit")
    if asked_tier:
        tier = asked_tier
    elif follow_up:
        tier = "deep" if point == "stuck" else "quick"
    else:
        tier = "deep" if deep_path else "standard"
    if tier == "deep" and sum(r.get("tier") == "deep" for r in calls(records)) >= config.max_deep:
        tier = "standard"
    return Decision("ask", tier=tier)


def proposal(parts: int) -> int:
    """How many consults to propose for work with this many parts."""
    return 1 + parts + max(2, parts // 2)
