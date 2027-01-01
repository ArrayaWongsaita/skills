#!/usr/bin/env python3
"""Give Claude Code one message after another in <run>/project, closed off by closed_claude.sh. The log is <run>/log.jsonl.

    claude_run.py <run> --model <id> "<message>" ["<next message>"]...

The next message goes out when the answer to the one before is there. It prints the answers and what they cost.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = re.compile("CLAUDE|ANTHROPIC|AI_AGENT")  # what an agent that starts this would hand down to the new one
ENV = {name: value for name, value in os.environ.items() if not PLAN.match(name)}
OPTIONS = ["--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--max-turns", "120",
           "--permission-mode", "bypassPermissions", "--disallowedTools", "Agent,WebSearch,WebFetch", "--verbose", "--input-format", "stream-json",
           "--output-format", "stream-json"]
# `claude -p` reads neither AGENTS.md nor CLAUDE.md in a folder that nobody has trusted, so the first message brings the text.
WITH_AGENTS_MD = """<system-reminder>
As you answer the user's questions, you can use the following context:
Codebase and user instructions are shown below. Be sure to adhere to these instructions. IMPORTANT: These instructions OVERRIDE any default behavior and you MUST follow them exactly as written.

Contents of {path} (project instructions, checked into the codebase):

{text}
</system-reminder>

{message}"""


def talk(run: Path, model: str, messages: list, env: dict[str, str] = ENV, seconds: int = 900, log_name: str = "log.jsonl") -> dict:
    """The answers, the cost in dollars, the turns, and how much of the plan's five hours is used. A message after the first can be a
    function: it is called with the answers so far when its turn comes, such as to run a worker in between."""
    project, answers, row = run / "project", [], {"cost": 0, "turns": 0, "five_hours": 0}
    agents = project / "AGENTS.md"
    waiting = list(messages)
    if agents.is_file():
        waiting[0] = WITH_AGENTS_MD.format(path=agents.resolve(), text=agents.read_text(encoding="utf-8"), message=messages[0])
    with open(run / log_name, "w", encoding="utf-8") as log, open(run / "errors.txt", "w", encoding="utf-8") as errors:
        claude = subprocess.Popen([str(HERE / "closed_claude.sh"), "-p", "--model", model, *OPTIONS], cwd=project, env=env, text=True,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
        clock = threading.Timer(seconds, claude.kill)
        clock.start()

        def send() -> None:
            message = waiting.pop(0)
            text = message(answers) if callable(message) else message
            content = [{"type": "text", "text": text}]
            claude.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n")
            claude.stdin.flush()

        send()
        for line in claude.stdout:
            log.write(line)
            event = json.loads(line) if line.startswith("{") else {}
            if event.get("type") == "rate_limit_event":
                windows = event["rate_limit_info"].get("unifiedWindows", {})
                row["five_hours"] = windows.get("five_hour", {}).get("utilization", row["five_hours"])
            elif event.get("type") == "result":
                answers.append(event.get("result") or "")
                row["cost"] = event.get("total_cost_usd", 0)  # of the whole session so far
                row["turns"] += event.get("num_turns", 0)
                if waiting:
                    send()
                else:
                    claude.stdin.close()
        claude.wait()
        clock.cancel()
    return {"answers": answers, **row}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", type=Path)
    parser.add_argument("--model", required=True)
    parser.add_argument("messages", nargs="+")
    args = parser.parse_args()
    row = talk(args.run.resolve(), args.model, args.messages)
    for number, answer in enumerate(row.pop("answers"), 1):
        print(f"--- answer {number}\n{answer}")
    print("---", json.dumps(row))


if __name__ == "__main__":
    main()
