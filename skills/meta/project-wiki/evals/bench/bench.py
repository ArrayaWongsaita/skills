#!/usr/bin/env python3
"""Give the tasks of tasks.py to a Claude model, in a made-up project whose wiki comes from a version of this skill, and judge each run.

    bench.py <label>=<folder of the skill> --model <id> --out <folder> [--tasks K1,L1] [--times 3] [--at-once 6] [--until 0.85]
    bench.py --out <folder>        the table of all runs in that folder, without a new one

`<label>=none` is the project without a wiki, and `<label>=sentence` the one with the same pages, two sentences about them in AGENTS.md
and no script: what does the skill bring that they do not? A2, F1, H1 and H2 ask for things that only the skill has. `N1+L1` is one session: when the first task is done it gets the second, and that one is
judged. A task with `after` takes two sessions: another agent does that task first, and the numbers are those of the second. Each run has
a project of its own under `--out`. ../fixtures/claude_run.py starts the sessions, so this runs on macOS only. `--until`: no new run once
that part of the plan's five hours is used.
The owner's plan pays for the runs: ask before you start one. bench.md says what they cost.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fixtures"))
import claude_run  # noqa: E402
from tasks import TASKS  # noqa: E402

SENTENCE = """
`wiki/` keeps what the code cannot tell you: rules, decisions with their reasons, and what went wrong. Start at `wiki/index.md`, read the pages for your task before you change code or answer a question about it, and keep them true.
"""
NOBODY = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Ann", "GIT_AUTHOR_EMAIL": "ann@lockbox.example",
          "GIT_COMMITTER_NAME": "Ann", "GIT_COMMITTER_EMAIL": "ann@lockbox.example"}
ENV = {**claude_run.ENV, **NOBODY}
MERGED_BRANCHES = [("refunds: give back only a part of a charge", ["app/billing"]),
                   ("handover: tell customers whose parcel found no locker", ["app/couriers", "app/customers"]),
                   ("kpis: the middle value for the hours until pickup", ["app/reports"]),
                   ("small things in sizes, labels, audit, errors and the store", ["."])]


def sh(folder: Path, *command: str) -> str:
    return subprocess.run(command, cwd=folder, env=ENV, check=True, capture_output=True, text=True).stdout


def unpack(name: str, folder: Path) -> None:
    """Write the files of lockbox/<name>.txt. Each begins with a line `=== <path>`."""
    for part in re.split(r"^=== ", (HERE / "lockbox" / f"{name}.txt").read_text(encoding="utf-8"), flags=re.M)[1:]:
        path, _, text = part.partition("\n")
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding="utf-8")


def add_a_sentence(project: Path) -> None:
    """The pages with an index, and two sentences about them: a wiki without this skill."""
    unpack("wiki", project)
    pages = sorted((project / "wiki").glob("*.md"))
    lines = [f"- [{page.stem}]({page.name}): {re.search(r'^summary: (.*)$', page.read_text(encoding='utf-8'), re.M)[1]}" for page in pages]
    (project / "wiki" / "index.md").write_text("\n".join(["# Project wiki", "", "One line per page.", "", *lines, ""]), encoding="utf-8")
    with open(project / "AGENTS.md", "a", encoding="utf-8") as file:
        file.write(SENTENCE)


def remember_the_wiki(run: Path) -> None:
    """Keep the lines of the wiki as they are now: the judge asks for the new ones."""
    pages = sorted((run / "project" / "wiki").glob("*.md"))
    lines = [line for page in pages if page.name != "index.md" for line in page.read_text(encoding="utf-8").splitlines() if line.strip()]
    (run / "before.json").write_text(json.dumps(lines), encoding="utf-8")


def prepare(run: Path, task: str, skill: str) -> Path:
    """The project for a run, with every page of its wiki compared and marked, and with nothing left to commit."""
    project = run / "project"
    unpack("project", project)
    if skill == "sentence":
        add_a_sentence(project)
    elif skill != "none":
        sh(project, sys.executable, str(Path(skill, "scripts", "setup.py").resolve()), ".")
        unpack("wiki", project)
        if TASKS[task].pages:
            unpack(TASKS[task].pages, project)
        pages = sorted(path.stem for path in (project / "wiki").glob("*.md") if path.name != "index.md")
        sh(project, sys.executable, "wiki/wiki.py", "checked", *pages)
    remember_the_wiki(run)
    sh(project, "git", "init", "-q", "-b", "main")
    for key, value in (("user.name", "Ann"), ("user.email", "ann@lockbox.example")):
        sh(project, "git", "config", key, value)
    sh(project, "git", "add", "-A")
    sh(project, "git", "commit", "-qm", "The lockers")
    if TASKS[task].merged:
        unpack("merged", project)
        for title, paths in MERGED_BRANCHES:
            sh(project, "git", "add", *paths)
            sh(project, "git", "commit", "-qm", title)
    if TASKS[task].change:
        unpack(TASKS[task].change, project)
    if TASKS[task].audit:
        shutil.copytree(skill, run / "skill", ignore=shutil.ignore_patterns("evals", "tests", "__pycache__"))
        sh(project, sys.executable, "wiki/wiki.py", "checked", *pages)
        sh(project, "git", "add", "-A")
        sh(project, "git", "commit", "-qm", "The wiki is compared")
    return project


def judge(run: Path, task: str) -> dict:
    """What judges.py says. The code it runs was written by a model, so it reaches neither the network nor your home folder."""
    home, python = Path.home(), Path(sys.base_prefix).resolve()
    profile = f"""(version 1) (allow default) (deny network*) (deny file-read-data file-write* (subpath "{home}")) (deny file-write* (subpath "/private/tmp"))
        (allow file-read-data (subpath "{HERE}") (subpath "{python}")) (allow file-read-data file-write* (subpath "{run.resolve()}"))"""
    command = [str(python / "bin" / "python3"), "-B", str(HERE / "judges.py"), task, str(run / "reply.txt"), str(run / "before.json")]
    done = subprocess.run(["sandbox-exec", "-p", profile, *command], cwd=run / "project", env=ENV, capture_output=True, text=True, timeout=60)
    try:
        return json.loads(done.stdout.splitlines()[-1])
    except (ValueError, IndexError):
        return {"works": False, "knew": False, "errors": [(done.stderr or done.stdout)[-300:]]}


class Bench:
    def __init__(self, out: Path, model: str, until: float):
        self.out, self.model, self.until, self.used = out, model, until, 0.0

    def run(self, label: str, skill: str, task: str) -> dict | None:
        if self.used >= self.until:
            return None
        run, tasks = self.out / f"{label}-{task}-{uuid.uuid4().hex[:6]}", task.split("+")
        run.mkdir(parents=True)
        prepare(run, tasks[-1], skill)
        if earlier := TASKS[tasks[-1]].after:
            self.talk(run, [earlier], "earlier")
            sh(run / "project", "git", "add", "-A")
            sh(run / "project", "git", "commit", "-qm", "Work of another day", "--allow-empty")  # without a wiki there may be nothing
            remember_the_wiki(run)
        return {"label": label, "model": self.model, "task": task, "run": run.name, **self.talk(run, tasks, "log"), "verdict": judge(run, tasks[-1])}

    def talk(self, run: Path, tasks: list[str], log: str) -> dict:
        """One session with these tasks, one after the other. Its last answer goes into reply.txt."""
        start, messages = time.time(), [message for name in tasks for message in (TASKS[name].first, TASKS[name].message) if message]
        row = claude_run.talk(run, self.model, messages, ENV, log_name=f"{log}.jsonl")
        self.used = max(self.used, row["five_hours"])
        answers = row.pop("answers")
        (run / "reply.txt").write_text(answers[-1] if len(answers) == len(messages) else "", encoding="utf-8")
        return {"seconds": round(time.time() - start), **row}


def table(rows: list[dict]) -> str:
    """The runs that passed, and the mean cost, turns and seconds of a run: for each task, label and model."""
    kinds = sorted({(row["model"], row["label"]) for row in rows})
    cells = defaultdict(list)
    for row in rows:
        for task in (row["task"], "all"):
            cells[task, row["model"], row["label"]].append(row)
    done = dict.fromkeys(row["task"] for row in rows)
    width = max([6, *(len(task) + 2 for task in done)])
    lines = [" " * width + "".join(f"{f'{label}, {model}':>36}" for model, label in kinds)]
    for task in [*(task for task in TASKS if task in done), *(task for task in done if task not in TASKS), "all"]:
        line = f"{task:{width}}"
        for kind in kinds:
            runs = cells[(task, *kind)]
            passed = sum(run["verdict"]["works"] and run["verdict"]["knew"] for run in runs)
            cost, turns, seconds = (sum(run.get(field) or 0 for run in runs) / max(1, len(runs)) for field in ("cost", "turns", "seconds"))
            line += f"{passed:>6}/{len(runs):<4} ${cost:.4f} {turns:5.1f} t {seconds:4.0f} s" if runs else " " * 36
        lines.append(line)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", nargs="?", help="<label>=<folder of the skill>, <label>=sentence or <label>=none")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--tasks", default=",".join(TASKS))
    parser.add_argument("--times", type=int, default=3)
    parser.add_argument("--at-once", type=int, default=6)
    parser.add_argument("--until", type=float, default=0.85)
    args = parser.parse_args()
    results = args.out.resolve() / "results.jsonl"
    if args.version:
        label, _, skill = args.version.partition("=")
        tasks = args.tasks.split(",")
        if not (label and skill and args.model) or not set("+".join(tasks).split("+")) <= set(TASKS):
            parser.error("it needs <label>=<folder>, --model and known tasks")
        bench = Bench(args.out.resolve(), args.model, args.until)
        with ThreadPoolExecutor(args.at_once) as pool:
            for done in as_completed([pool.submit(bench.run, label, skill, task) for _ in range(args.times) for task in tasks]):
                try:
                    row = done.result()
                except Exception as error:  # the other runs are paid for, too
                    print(f"a run broke: {error!r}", flush=True)
                    continue
                if row is None:
                    continue
                with open(results, "a", encoding="utf-8") as file:
                    file.write(json.dumps(row, ensure_ascii=False) + "\n")
                verdict = row["verdict"]
                print(row["run"], "passed" if verdict["works"] and verdict["knew"] else f"FAILED {json.dumps(verdict, ensure_ascii=False)}", flush=True)
        if bench.used >= args.until:
            print(f"stopped: {bench.used:.0%} of the plan's five hours are used")
    print(table([json.loads(line) for line in results.read_text(encoding="utf-8").splitlines()]))


if __name__ == "__main__":
    main()
