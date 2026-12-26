#!/usr/bin/env python3
"""Ask Claude for advice at a fixed point of a session the user turned claude-advisor on in."""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import find_session
import read_opencode
import rules
import snapshot
from ask_claude import Answer, ask
from history import HistoryError, Session, Step, cut_middle, render
from masking import mask_step
from records import Config, ConfigError, Records, load_config, write_default_config
from secrets_scan import scrub

BRIEF = Path(__file__).resolve().parents[1] / "references" / "brief.md"
RULE_FILES = ("AGENTS.md", "CLAUDE.md")
RULE_FILE_LIMIT = 20_000
TIMEOUT = 540
VIBE_TIMEOUT = 280  # Vibe stops a shell command after 300 seconds at most
WAITING = "Asking Claude, up to {} minutes. Change no file until the answer is here."
NEXT = ("Next: `plan` before the first write, `stuck` when the same check failed twice after a fix, "
        "`done` when the work is saved and checked, before you say it is finished.")
ASK_USER = ("Ask the user; if nobody is there, end your turn and say why. "
            "In a `foreman` job, mark the unit `blocked` and go on with the others.")
AFTER = {
    "go": "Go on.",
    "change": "Make these changes and run each check. After `done`, ask `done` once more.",
    "stop": f"Change nothing more. {ASK_USER}",
}
AFTER_FOLLOW_UP = ("Make these changes and run each check. This was the last look at this review: "
                   "list what is left in your report. Do not ask about this again.")
CAUSES = {
    "not-turned-on": "The user did not turn claude-advisor on in this session. Go on without it.",
    "no-session": "This session's history was not found, so there is no advice here.",
    "no-question": "Give the question on stdin.",
    "limit": "No consult is left for this point; the last one is kept for `done`. Only the user raises the limit.",
    "git-failed": "git could not show the work, so Claude was not asked.",
    "files-failed": "A file this script needs could not be read or written.",
    "raise-needs-user": "Only the user raises the limit, and the user has written nothing since the last change.",
}


class Refused(Exception):
    def __init__(self, cause: str, why: str = "") -> None:
        super().__init__(cause)
        self.cause, self.why = cause, why


def _limit(text: str) -> str:
    if not re.fullmatch(r"\+?[0-9]+", text):
        raise argparse.ArgumentTypeError("a whole number such as 12, or +5")
    return text


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--on", action="store_true", help="start: record where the work stands")
    what.add_argument("--point", choices=rules.POINTS, help="ask at this point; the question comes on stdin")
    what.add_argument("--summary", action="store_true", help="what was reviewed in this session")
    what.add_argument("--setup", action="store_true", help="write the settings file, if there is none")
    parser.add_argument("--limit", type=_limit, metavar="N|+N", help="how many consults the user allows; 0 is off")
    parser.add_argument("--tier", choices=("quick", "standard", "deep"), help="only when the user asked for it")
    parser.add_argument("--config", type=Path, default=Path.home() / ".config/claude-advisor/config.toml")
    parser.add_argument("--records", type=Path, default=Path.home() / ".cache/claude-advisor")
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--opencode", default="opencode")
    return parser


def _find_session(args: argparse.Namespace) -> tuple[Session, dict | None]:
    """The session, and where the work stood at `--on` when only a word in the history connects the two."""
    session_id = os.environ.get("OPENCODE_SESSION_ID", "")
    try:
        if session_id and not os.environ.get("VIBE_SESSION") and not find_session.cmd_session_id(os.environ):
            return read_opencode.read(session_id, args.opencode), None
        return find_session.find(os.environ, Path.cwd(), args.records)
    except HistoryError as error:
        raise Refused("no-session", str(error)) from error


def _where_it_stands() -> dict:
    top = snapshot.top_folder(Path.cwd())
    if not top:
        return {"folder": str(Path.cwd()), "tree": None, "early": []}
    tree = snapshot.start_tree(top)
    return {"folder": str(top), "tree": tree, "early": snapshot.changed(top, tree, snapshot.take(top))}


def _turn_on_unseen(args: argparse.Namespace, config: Config) -> None:
    """`--on` before the history shows the session or the user's whole message: keep the start for the next call."""
    limit = config.max_calls
    if args.limit is not None:
        limit = limit + int(args.limit) if args.limit.startswith("+") else int(args.limit)
    marker = find_session.remember(args.records, Path.cwd(), {**_where_it_stands(), "limit": limit},
                                   find_session.cmd_session_id(os.environ))
    print(f"advisor on, 0/{limit} used ({marker})\n{NEXT}")


class Consult:
    """One call of this command, in one session."""

    def __init__(self, args: argparse.Namespace, config: Config) -> None:
        self.args, self.config = args, config
        self.session, start = _find_session(args)
        self.records = Records(args.records, self.session.id)
        self.log = self.records.all()
        if start and rules.turned_on(self.session) and not any(r["kind"] == "on" for r in self.log):
            limit = start.pop("limit", config.max_calls)
            self.add("on", **start)
            if limit != config.max_calls:
                self.add("limit", before=config.max_calls, limit=limit)

    def used(self) -> str:
        return f"{len(rules.calls(self.log))}/{rules.limit_now(self.log, self.config)}"

    def add(self, kind: str, **values: object) -> None:
        self.records.add(kind, **values)
        self.log = self.records.all()

    def start(self) -> dict:
        """The record of the start, made now if the session has none."""
        found = next((r for r in self.log if r["kind"] == "on"), None)
        if found:
            return found
        try:
            self.add("on", **_where_it_stands())
        except snapshot.SnapshotError as error:
            raise Refused("git-failed", str(error)) from error
        return self.start()

    def set_limit(self, text: str) -> None:
        now = rules.limit_now(self.log, self.config)
        new = now + int(text) if text.startswith("+") else int(text)
        if new > now and not rules.may_raise(self.session, self.log):
            raise Refused("raise-needs-user", f"{self.used()} used")
        if new != now:
            self.add("limit", before=now, limit=new)

    def turn_on(self) -> None:
        self.start()
        if self.args.limit is None and rules.limit_now(self.log, self.config) == 0:
            self.set_limit(str(self.config.max_calls))
        print(f"advisor on, {self.used()} used\n{NEXT}")

    def ask(self, point: str, question: str) -> int:
        try:
            return self._ask(point, question)
        except snapshot.SnapshotError as error:
            self.add("call", point=point, status="failed", cause="git-failed")
            raise Refused("git-failed", str(error)) from error

    def _base(self, folder: Path, start: dict, last: dict | None) -> tuple[str | None, bool]:
        """The tree to compare with, and whether the last one was lost: git removes old snapshots by itself."""
        if last is None or not start["tree"]:
            return start["tree"], False
        if last.get("tree") and snapshot.exists(folder, last["tree"]):
            return last["tree"], False
        return start["tree"], True

    def _ask(self, point: str, question: str) -> int:
        start = self.start()
        folder, tree = Path(start["folder"]), None
        done = rules.calls(self.log, "done")
        base_at = done[-1]["at"] if done else 0
        base, lost = self._base(folder, start, done[-1] if done else None)
        changed = lines = None
        remarks = []
        if start["tree"]:
            unread: list[str] = []
            tree = snapshot.take(folder, unread)
            changed = snapshot.changed(folder, base, tree)
            inner = snapshot.nested(folder)
            # Work that the diff cannot show is never "a small edit".
            lines = None if inner or unread or lost else snapshot.line_count(folder, base, tree)
            remarks += [f"Not shown, a repository of its own: {snapshot.name_list(inner)}"] if inner else []
            remarks += [f"Not shown, no permission to read: {snapshot.name_list(unread)}"] if unread else []
        follow_up = rules.is_follow_up(point, self.session, self.log)
        decision = rules.decide(point, self.args.tier, self.session, self.log, self.config, changed, lines)
        if decision.action != "ask":
            if decision.action == "skip":
                self.add("call", point=point, status="skipped", lines=lines)
                print(f"A small edit after a `go` ({lines} lines): not reviewed again. Say so in the report.")
                print(f"status=skipped exit=0 point={point} calls={self.used()}\n{NEXT}")
                return 0
            self.add("call", point=point, status="failed", cause=decision.cause)
            raise Refused(decision.cause, f"{self.used()} used")

        steps = self.session.steps
        if decision.tier == "quick" and follow_up:
            last = rules.calls(self.log, point)[-1]
            base_at = last["at"]
            base, lost = self._base(folder, start, last)
            steps = tuple(s for s in steps if s.kind == "user" or s.at > base_at)
        if lost:
            remarks.append("The last snapshot is gone, so this is everything since the start.")
        diff = "\n".join([*remarks, self._diff(folder, base, tree, start)])
        text = self._input(point, question, steps, base_at, diff, folder)
        model, effort = self.config.tiers[decision.tier]
        timeout = VIBE_TIMEOUT if os.environ.get("VIBE_SESSION") else TIMEOUT
        print(WAITING.format(timeout // 60), flush=True)
        answer = ask(text, folder, model, effort, claude=self.args.claude, timeout=timeout)
        return self._report(point, decision.tier, model, effort, answer, follow_up, tree)

    def _diff(self, folder: Path, base: str | None, tree: str | None, start: dict) -> str:
        if not base or not tree:
            return "Files edited (no git here): " + (snapshot.name_list(_edited(self.session.steps)) or "none seen")
        text = snapshot.diff(folder, base, tree, self.config.diff) or "No file changed."
        if base == start["tree"] and start.get("early"):
            text = f"Already changed when the advisor was turned on: {snapshot.name_list(start['early'])}\n{text}"
        return text

    def _input(self, point: str, question: str, steps: tuple[Step, ...], since: int, diff: str, folder: Path) -> str:
        parts = []
        for name in RULE_FILES:
            try:
                text = (folder / name).read_text(encoding="utf-8", errors="replace").strip()
            except OSError:
                continue
            if text and text != "@AGENTS.md":
                parts.append((f"The project's {name}", cut_middle(scrub(text, os.environ)[0], RULE_FILE_LIMIT)))
        parts.append(("The session so far", render([mask_step(s, os.environ) for s in steps], since,
                                                      self.config.limits)))
        parts.append(("What changed in the files", diff))
        advice = []
        for record in rules.calls(self.log):
            try:
                advice.append(f"At `{record['point']}`:\n{Path(record['advice']).read_text(encoding='utf-8')}")
            except OSError:
                continue
        if advice:
            parts.append(("Your earlier advice in this session", "\n".join(advice)))
        parts.append((f"The agent's question, at the point `{point}`", question))
        body = "\n\n".join(f"===== {title} =====\n{text}" for title, text in parts)
        return f"{BRIEF.read_text(encoding='utf-8')}\n{scrub(body, os.environ)[0]}\n"

    def _report(self, point: str, tier: str, model: str, effort: str, answer: Answer, follow_up: bool,
                tree: str | None) -> int:
        path = None
        if answer.status == "done":
            advice = _advice(answer)
            path = str(self.records.save_advice(advice))
            print(advice)
        self.add("call", point=point, tier=tier, model=answer.model or model, effort=effort, verdict=answer.verdict,
                 status=answer.status, cause=answer.cause, follow_up=follow_up, tree=tree, tokens=answer.tokens,
                 cost=answer.cost, seconds=round(answer.seconds, 1), advice=path, note=answer.note)
        if answer.note:
            print(f"{'Tell the user' if answer.status == 'done' else 'Note'}: {answer.note}")
        fields = [f"status={answer.status}", f"exit={answer.exit}"]
        fields += [f"cause={answer.cause}"] if answer.cause else []
        fields += [f"point={point}", f"tier={tier}"]
        fields += [f"verdict={answer.verdict}"] if answer.verdict else []
        fields += [f"calls={self.used()}"]
        fields += [] if tree else ["diff=none"]
        fields += [f"advice={path}"] if path else []
        print(" ".join(fields))
        if answer.status != "done":
            print(_not_reviewed(point))
            return 1
        ends = follow_up and answer.verdict == "change"
        print(f"{AFTER_FOLLOW_UP if ends else AFTER[answer.verdict]}\n{NEXT}")
        return 0

    def summary(self) -> None:
        print(f"Advisor: {self.used()} consults used")
        for record in self.log:
            if record["kind"] == "limit":
                print(f"- limit {record['before']} -> {record['limit']}")
            elif record["kind"] == "call" and record["status"] == "done":
                print(f"- {record['point']}: {record['verdict']} ({record['tier']})")
            elif record["kind"] == "call" and record["status"] == "skipped":
                print(f"- {record['point']}: skipped, a small edit after a go")
            elif record["kind"] == "call":
                print(f"- {record['point']}: not reviewed ({record.get('cause') or record['status']})")
        notes = [r["note"] for r in rules.calls(self.log) if r.get("note")]
        if notes:
            print(f"- {notes[-1]}")
        start = next((r for r in self.log if r["kind"] == "on"), None)
        done = rules.calls(self.log, "done")
        if not start or not start["tree"]:
            print("No git here: what changed after the last review is not known."
                  if done else "No `done` review.")
            return
        folder = Path(start["folder"])
        base, lost = self._base(folder, start, done[-1] if done else None)
        if lost:
            print("What changed after the last review is not known: git removed that snapshot.")
            return
        inner = snapshot.nested(folder)
        names = snapshot.name_list(snapshot.changed(folder, base, snapshot.take(folder))) or "nothing"
        names += f". Never shown, repositories of their own: {snapshot.name_list(inner)}" if inner else ""
        print(f"Changed after the last review: {names}" if done else f"No `done` review. Changed: {names}")


def _edited(steps: tuple[Step, ...]) -> list[str]:
    names = []
    for step in steps:
        if step.kind == "call" and re.search(r"write|edit|patch|replace", step.name, re.I):
            try:
                data = json.loads(step.input)
            except ValueError:
                continue
            for key in ("path", "filePath", "file_path"):
                if isinstance(data, dict) and isinstance(data.get(key), str) and data[key] not in names:
                    names.append(data[key])
    return names


def _advice(answer: Answer) -> str:
    lines = [f"Verdict: {answer.verdict}"]
    for number, point in enumerate(answer.points, start=1):
        place = f"{point['file']}{':' + str(point['line']) if point.get('line') else ''} — " if point.get("file") else ""
        lines.append(f"{number}. {place}{point.get('problem', '')}\n   Check: {point.get('check', '')}")
    return "\n".join(lines)


def _not_reviewed(point: str) -> str:
    if point == "stuck":
        return f"Not advised. {ASK_USER}"
    return "This point is not reviewed. Go on, and say \"not reviewed\" in the report."


def _run(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    if args.setup:
        print(f"Settings written to {args.config}" if write_default_config(args.config)
              else f"Settings are already there: {args.config}")
        return 0
    question = ""
    if args.point and not sys.stdin.isatty():
        question = sys.stdin.read().strip()
    try:
        consult = Consult(args, config)
    except Refused as refused:
        in_opencode = os.environ.get("OPENCODE_SESSION_ID")
        if not args.on or in_opencode or refused.cause != "no-session":
            raise
        _turn_on_unseen(args, config)
        return 0
    if args.summary:
        consult.summary()
        return 0
    if args.limit == "0" and not args.on:
        consult.set_limit("0")  # off is always allowed
        print("limit is now 0: the advisor is off")
        return 0
    if not rules.turned_on(consult.session):
        if args.on and find_session.cmd_session_id(os.environ):
            _turn_on_unseen(args, config)  # the note of a turn is cut; the next call sees the whole message
            return 0
        raise Refused("not-turned-on")
    if args.point and not question:
        raise Refused("no-question")
    if args.limit is not None:
        consult.set_limit(args.limit)
        if not args.on:
            print(f"limit is now {rules.limit_now(consult.log, config)}, {consult.used()} used")
    if args.on:
        consult.turn_on()
    return consult.ask(args.point, question) if args.point else 0


def main() -> int:
    parser = _parser()
    args = parser.parse_args()
    if not (args.on or args.point or args.summary or args.setup or args.limit is not None):
        parser.error("say what to do: --on, --point, --limit, --summary or --setup")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        return _run(args)
    except ConfigError as error:
        print(f"advise.py: {error}", file=sys.stderr)
        return 2
    except (Refused, snapshot.SnapshotError, OSError) as error:
        refused = error if isinstance(error, Refused) else Refused(
            "git-failed" if isinstance(error, snapshot.SnapshotError) else "files-failed", str(error))
        print(CAUSES[refused.cause] + (f" ({refused.why})" if refused.why else ""))
        point = f" point={args.point}" if args.point else ""
        print(f"status=failed exit=1 cause={refused.cause}{point}")
        if args.point and refused.cause not in ("not-turned-on", "no-question"):
            print(_not_reviewed(args.point))
        return 1


if __name__ == "__main__":
    sys.exit(main())
