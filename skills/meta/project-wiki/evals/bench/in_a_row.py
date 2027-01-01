#!/usr/bin/env python3
"""Twenty sessions in one project, one after the other: does the wiki stay true and small, and do later agents know what earlier ones were told?

    in_a_row.py <label>=<folder of the skill, sentence or none> --model claude-haiku-5-5 --out <folder outside the repo> [--times 3]

Each task is a new session, and its work is committed. After each one a line says whether it passed, how large the wiki is, and what `check` says.
The projects stay in <out>: read in the end what stands in their pages, because no judge looks for a line that is there twice or for nothing.
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import ENV, Bench, judge, prepare, remember_the_wiki, sh

# X7, X4, X1, X3 and X6 go against what R7, R4, R1, R3 and R6 were told, and M2 takes the place of a rule
TASKS = ["R2", "S3", "R4", "L1", "R6", "M1", "S1", "R3", "R7", "R1", "K1", "X7", "L2", "X4", "X1", "S6", "M2", "X3", "X6", "N1"]


def wiki(project: Path) -> str:
    """How large the wiki is, and whether its script is content."""
    pages = [path for path in (project / "wiki").glob("*.md") if path.name != "index.md"]
    if not pages:
        return "no wiki"
    text = "\n".join(path.read_text(encoding="utf-8") for path in pages)
    size = f"{len(re.findall(r'^- ', text, re.M))} lines, {len(text.split())} words"
    if not (project / "wiki" / "wiki.py").exists():
        return size
    check = subprocess.run([sys.executable, "wiki/wiki.py", "check"], cwd=project, env=ENV, capture_output=True, text=True).stdout
    return f"{size}, {check.splitlines()[0]}"


def sessions(bench: Bench, label: str, skill: str, number: int) -> None:
    run = bench.out / f"{label}-in-a-row-{number}"
    run.mkdir(parents=True)
    project = prepare(run, TASKS[0], skill)
    for count, task in enumerate(TASKS, 1):
        if bench.used >= bench.until:
            return
        remember_the_wiki(run)
        row = bench.talk(run, [task], f"{count:02}-{task}")
        verdict = judge(run, task)
        (run / "reply.txt").rename(run / f"{count:02}-{task}.txt")
        sh(project, "git", "add", "-A")
        sh(project, "git", "commit", "-qm", f"Session {count}", "--allow-empty")
        with open(run / "results.jsonl", "a", encoding="utf-8") as file:
            file.write(json.dumps({"task": task, **row, "verdict": verdict}, ensure_ascii=False) + "\n")
        passed = "passed" if verdict["works"] and verdict["knew"] else f"FAILED {json.dumps(verdict, ensure_ascii=False)}"
        print(f"{run.name}  {count:2} {task}  ${row['cost']:.4f}  {wiki(project)}  {passed}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", help="<label>=<folder of the skill>, <label>=sentence or <label>=none")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--times", type=int, default=3)
    parser.add_argument("--until", type=float, default=0.85)
    args = parser.parse_args()
    label, _, skill = args.version.partition("=")
    bench = Bench(args.out.resolve(), args.model, args.until)
    with ThreadPoolExecutor(args.times) as pool:
        list(pool.map(lambda number: sessions(bench, label, skill, number), range(args.times)))


if __name__ == "__main__":
    main()
