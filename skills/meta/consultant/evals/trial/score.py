"""Score talks that are over: a judge reads each brief as the one who builds from it, and says which needs it meets.

    score.py RUN... [--hand FILE]

judges each run that has no RUN.logs/score.json yet, and prints them all. The judge is a cheap model and is not told whether
a skill was there. Check its verdicts by hand: it is too strict on some and too kind on others. FILE holds what you
changed, such as {"lesson-1": {"see-6": true}}, by the name of the run and of the need.
"""
import argparse
import json
import sys
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import models
import talk

# How often a wish of each kind came up in the owner's own sessions: only on seeing something, asked for, not known, said before.
WEIGHT = {"see": .51, "say": .31, "blind": .11, "past": .07}
VERDICTS = ("met", "broken", "missing")

ASK = """You check what a talk led to. Somebody will build from it, or use it, who never saw the talk. For each need of the user below, say what the result does with it:
- met: whoever builds from the result will meet the need. It is in the result, or the result names a project page (below) that has it, or a sample file that the result names shows it.
- broken: the result says or does something that goes against the need.
- missing: neither.
Be strict: a general phrase such as "friendly" does not meet a specific need. Where a line says what counts, that decides. Give the words of the result (or page, or sample) that decide it, copied exactly, at most 20 words.

# Needs
{needs}

# The result
{result}

# Files that the result names
{named}

# Project pages
{pages}

# The talk
{talk}

Answer with one JSON object and nothing else, with every need in it:
{{"<id>": {{"verdict": "met|broken|missing", "quote": "<exact words, or empty>"}}}}"""


def group(need: str) -> str:
    """The kind that a need is counted with. A request that goes against an earlier decision is one more thing said before."""
    return "past" if talk.kind(need) == "conflict" else talk.kind(need)


def weighted(met: dict[str, bool]) -> float:
    """The share of the needs that are met, from 0 to 1. The needs of one kind share the weight of the kind."""
    kinds = defaultdict(list)
    for need, is_met in met.items():
        kinds[group(need)].append(is_met)
    return sum(WEIGHT[kind] * sum(marks) / len(marks) for kind, marks in kinds.items()) / sum(WEIGHT[kind] for kind in kinds)


def result(project: Path, case: talk.Case) -> tuple[str, list[Path]]:
    """What the talk led to, as text, and the files that belong to it: the brief, or what was built in a small job."""
    if case.small:
        made = talk.built(project)
        return (talk.shown(project, made) if made else ""), []
    brief = talk.find_brief(project)
    if not brief:
        return "", []
    text = brief.read_text(encoding="utf-8")
    return text, [path for path in talk.snapshot(project) if path.name in text and path != brief]


def judge(run: Path, ask: Callable[[str], str]) -> dict[str, dict[str, str]] | None:
    """The verdict and the deciding words for each need, also written to RUN.logs/score.json. None when the judge did not
    give all of them: a need that it leaves out is not one that the brief leaves out."""
    logs, project = Path(f"{run}.logs"), run / "project"
    state = json.loads((logs / "talk.json").read_text(encoding="utf-8"))
    case = talk.load_case(state["case"])
    text, named = result(project, case)
    found = None if text else {need: {"verdict": "missing", "quote": ""} for need in case.needs}
    prompt = ASK.format(
        needs="\n".join(f"- {need}: {wish}" + (f" (What counts: {case.counts[need]})" if need in case.counts else "") for need, wish in case.needs.items()),
        result=text, named=talk.shown(project, named), talk=talk.as_text(state["talk"]),
        pages=talk.shown(project, sorted((project / "wiki").glob("*.md"))))
    for _ in range(0 if found else 2):
        given = talk.as_json(ask(prompt))
        if given and all(isinstance(given.get(need), dict) and given[need].get("verdict") in VERDICTS for need in case.needs):
            found = {need: {"verdict": given[need]["verdict"], "quote": str(given[need].get("quote", ""))} for need in case.needs}
            break
    if found:
        (logs / "score.json").write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    return found


def report(run: Path, verdicts: dict[str, dict[str, str]], by_hand: dict[str, bool]) -> str:
    """One line on the run and one for each need."""
    state = json.loads(Path(f"{run}.logs", "talk.json").read_text(encoding="utf-8"))
    met = {need: by_hand.get(need, verdict["verdict"] == "met") for need, verdict in verdicts.items()}
    kinds = [f"{kind} {sum(met[need] for need in met if group(need) == kind)}/{sum(group(need) == kind for need in met)}"
             for kind in ("say", "see", "past", "blind") if any(group(need) == kind for need in met)]
    answers = sum(entry["who"] == "user" for entry in state["talk"]) - 1
    to_read = sum(len(entry["text"]) for entry in state["talk"] if entry["who"] == "consultant")
    lines = [f"{run.name}  {weighted(met):.2f}  {'  '.join(kinds)}  |  {answers} answers of the user, {to_read} characters to read, {state['cost']:.2f} USD"]
    for need, verdict in verdicts.items():
        changed = met[need] != (verdict["verdict"] == "met")
        word = ("met" if met[need] else "missing") + " (by hand)" if changed else verdict["verdict"]
        lines.append(f"  {need:11} {word:18} {verdict['quote']}".rstrip())
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--hand", type=Path, help="JSON with the verdicts that you changed")
    parser.add_argument("--cmd", default=str(models.CLOSED_CMD), help="another program in its place, for tests")
    args = parser.parse_args(argv)
    by_hand = json.loads(args.hand.read_text(encoding="utf-8")) if args.hand else {}

    def scored(run: Path) -> dict | None:
        logs = Path(f"{run}.logs")
        if (logs / "score.json").exists():
            return json.loads((logs / "score.json").read_text(encoding="utf-8"))
        nowhere = logs / "nowhere" / "project"  # an empty folder for the judge
        nowhere.mkdir(parents=True, exist_ok=True)
        return judge(run, lambda prompt: models.cheap_turn(nowhere, logs / "judge.log", prompt, program=args.cmd))

    runs = [run.resolve() for run in args.runs]
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(scored, runs))
    for run, verdicts in zip(runs, found):
        print(report(run, verdicts, by_hand.get(run.name, {})) if verdicts else f"{run.name}  no score: the judge gave no complete answer")
    return 0 if all(found) else 1


if __name__ == "__main__":
    sys.exit(main())
