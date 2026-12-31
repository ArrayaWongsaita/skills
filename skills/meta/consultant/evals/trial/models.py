"""The two models of a trial: Claude, who is the consultant, and a cheap one, who plays the user and the judge.

    models.py RUN MESSAGE [--model sonnet]

sends one message to a new Claude session in RUN/project, where it may run any command, and prints the answer. That is how
a finished brief gets to the session that builds from it.

Both use the owner's plans: Claude Code for the first, Command Code for the second. The tests put stand-ins in their place.
"""
import argparse
import json
import os
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

META = Path(__file__).resolve().parents[3]  # skills/meta: the scripts of other skills are used from the same checkout
sys.path.insert(1, str(META / "claude-advisor" / "scripts"))
from ask_claude import clean_env  # noqa: E402

CMD_TURN = META / "cmd-delegate" / "scripts" / "cmd_turn.py"
CLOSED_CMD = META / "project-wiki" / "evals" / "fixtures" / "closed_cmd.sh"
NO_SUPERPOWERS = {"enabledPlugins": {"superpowers@claude-plugins-official": False}}
TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch", "Skill", "Bash"]
SAFE_COMMANDS = ["Bash(python3 *)", "Bash(ls *)", "Bash(mkdir *)", "Bash(cat *)"]
SECONDS = 1200


@dataclass
class Turn:
    """What Claude did with one message. `text` is empty when there is no answer, and `note` says why."""
    text: str
    session: str
    note: str = ""
    tools: list[str] = field(default_factory=list)
    cost: float = 0.0  # of the session until now, as Claude Code counts it


def settings(log: Path) -> dict[str, str]:
    """The environment for Claude: no key of the owner's, and no login for GitHub. A played user says yes to a lot, and one
    said it to filing an issue."""
    logged_out = log.parent / "no-github"
    logged_out.mkdir(exist_ok=True)
    kept = {name: value for name, value in clean_env(os.environ).items() if name not in ("GH_TOKEN", "GITHUB_TOKEN")}
    return kept | {"GH_CONFIG_DIR": str(logged_out)}


def claude_turn(project: Path, log: Path, message: str, session: str | None = None, *, model: str = "sonnet", plain: bool = False,
                build: bool = False, program: str = "claude", timeout: float = SECONDS) -> Turn:
    """Send one message, in a new session or in `session`. `plain` is for a talk without the skill: superpowers, which would
    lead such a talk, is off. `build` lets Claude run any command."""
    name = session or str(uuid.uuid4())
    call = [program, "-p", "--model", model, "--effort", "medium", "--output-format", "stream-json", "--verbose",
            "--permission-mode", "acceptEdits", "--permission-prompts", "none", "--strict-mcp-config", "--tools", ",".join(TOOLS),
            "--allowedTools", ",".join(TOOLS if build else TOOLS[:-1] + SAFE_COMMANDS)]
    call += ["--settings", json.dumps(NO_SUPERPOWERS)] if plain else []
    call += ["--resume", name] if session else ["--session-id", name]
    try:
        done = subprocess.run(call, input=message, capture_output=True, text=True, encoding="utf-8", cwd=project,
                              env=settings(log), timeout=timeout)
    except subprocess.TimeoutExpired:
        return Turn("", name, f"no answer in {timeout:g} second(s)")
    log.write_text(done.stdout + done.stderr, encoding="utf-8")
    events = json_lines(done.stdout)
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    turn = Turn((result.get("result") or "").strip(), result.get("session_id") or name, "", tools_used(events), result.get("total_cost_usd") or 0.0)
    if plain and any("superpowers" in json.dumps(e.get("plugins")) for e in events if e.get("subtype") == "init"):
        turn.text, turn.note = "", "superpowers was loaded, so this is no talk without a skill"
    elif not turn.text or result.get("is_error"):
        turn.note = turn.text or done.stderr.strip()[-300:] or f"exit code {done.returncode}, {result.get('subtype', 'no result')}"
        turn.text = ""
    return turn


def json_lines(output: str) -> list[dict]:
    """The JSON objects of an event stream; any other line is left out."""
    found = []
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            found.append(event)
    return found


def tools_used(events: list[dict]) -> list[str]:
    """One line for each tool call, such as "Write /tmp/run/project/brief.md"."""
    lines = []
    for event in events:
        parts = event["message"].get("content") if event.get("type") == "assistant" and isinstance(event.get("message"), dict) else None
        for part in parts if isinstance(parts, list) else []:
            if part.get("type") == "tool_use":
                given = part.get("input") or {}
                what = next((given[key] for key in ("file_path", "command", "skill", "query", "url", "pattern") if given.get(key)), "")
                lines.append(f"{part['name']} {what}".strip()[:300])
    return lines


def cheap_turn(folder: Path, log: Path, message: str, *, effort: str = "high", program: str = str(CLOSED_CMD)) -> str:
    """One answer of the cheap model, in a new session of its own in `folder`. Empty when it gave none."""
    events = Path(f"{log}.events.jsonl")
    events.unlink(missing_ok=True)  # or the answer of an earlier call would stand for one that did not start
    subprocess.run([sys.executable, str(CMD_TURN), "--cmd", program, "--dir", str(folder), "--out", str(log), "--effort", effort,
                    "--timeout", str(SECONDS), "--max-turns", "40", "--", message], capture_output=True, text=True)
    lines = json_lines(events.read_text(encoding="utf-8", errors="replace")) if events.exists() else []
    result = next((e for e in reversed(lines) if e.get("type") == "result"), {})
    return (result.get("finalText") or "").strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("run", type=Path, help="the folder of a talk that has a finished brief")
    parser.add_argument("message")
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--claude", default="claude", help="another program in its place, for tests")
    args = parser.parse_args(argv)
    run = args.run.resolve()
    logs = Path(f"{run}.logs")
    logs.mkdir(exist_ok=True)
    turn = claude_turn(run / "project", logs / "build.log", args.message, model=args.model, build=True, program=args.claude)
    print("\n".join(turn.tools), turn.text or f"no answer: {turn.note}", f"{turn.cost:.2f} USD", sep="\n\n")
    return 0 if turn.text else 1


if __name__ == "__main__":
    sys.exit(main())
