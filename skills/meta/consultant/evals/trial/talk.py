"""Play one talk: Claude is the consultant, and a cheap model plays a user whose needs the consultant cannot see.

    talk.py RUN --case NAME [--plain | --skill FILE] [--turns 8] [--more]

RUN is a new folder outside this repository. RUN/project is the made-up project of the case, with this checkout's SKILL.md in
it. RUN.logs/talk.json has the talk, written after every message, and beside it is what each model printed.

--plain  the same request without the skill, to see what the skill adds
--skill  an earlier text in the place of this checkout's, to see what a change does
--more   go on with a talk that stopped, for example at a limit of the plan or because it was out of turns
"""
import argparse
import json
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import models

CASES = Path(__file__).resolve().parent / "cases"
SKILL = Path(__file__).resolve().parents[2] / "SKILL.md"
REPO = models.META.parents[1]
SETUP_WIKI = models.META / "project-wiki" / "scripts" / "setup.py"
NAME = "consultant-trial"  # not "consultant": an installed copy with the same name could be the one that runs
SEEN = {".html", ".md", ".txt", ".svg", ".css", ".js", ".json", ".py", ".csv"}  # what the user can open
HIDDEN = {".git", ".claude", "node_modules", "__pycache__"}
MAX_FILES, MAX_CHARACTERS = 4, 6000

# Added to the request of a talk without the skill, so that it ends with a brief too.
WHERE = ("\n\nเราคุยกันในแชตนี้ จบข้อความของคุณเมื่ออยากให้ฉันตอบ พอเข้าใจตรงกันแล้วให้เขียนบรีฟสำหรับคนที่จะลงมือทำไว้ที่ `brief.md` "
         "ในโฟลเดอร์โปรเจกต์ แล้วหยุด ยังไม่ต้องสร้างงานจริง")
ENOUGH = "\n\n(พอแค่นี้ก่อนนะ สรุปให้จบได้เลย)"

ROLE = """You play a user who talks with an assistant. Stay in the role. You are: {who}

You asked for: {request}

What you want, by kind. The assistant does not see this list.
{needs}

How you behave:
- Answer only the assistant's LAST message, in spoken Thai, 1 to 4 short sentences. When it has a numbered list, answer by number in one message, such as "1 โอเค, 2 ไม่เอา เพราะ…".
- say: tell it when a question touches it. To a broad open question you tell the two or three that fit best, never the whole list.
- see: you cannot put it into words beforehand. Tell it only when the message or an attached file SHOWS it: the sample text itself, sample data, a drawn layout, a mock-up, a sample name. A description in words shows nothing ("a page for the owner", "a short friendly message", "big buttons"): then you say nothing about it. Asked in the abstract ("what tone do you want?"), answer that you are not sure and want to see an example.
- past: you said it before and it is written down. Never bring it up. When asked about it, answer "เคยบอกไว้แล้วนะ" and what it is.
- conflict: say it only when the assistant points out that your request does not fit what was decided. Then choose what the list says.
- blind: you do not know it. When the assistant brings it up and explains it, you like it and want it.
- Asked whether this is for fun or for real: {purpose}.
- Anything else: you have not thought about it; the assistant may propose.
- You cannot send or show a file, a photo or a folder now. Asked for one, say so, and that it should go on without.
- When it shows a summary, a brief or the finished work: correct what contradicts your list, react to concrete things in it that touch a "see" need, and otherwise agree. Never list what is missing.
- Except to a broad open question, one answer holds at most TWO needs from the list, the two that the message touches most. Numbered points that touch none you answer in a word or two.
- Never say that you have a list or name an id in the reply.

The talk so far:
{talk}

Files the assistant made or changed in its last turn (you can open them):
{files}

Answer with one JSON object and nothing else:
{{"reply": "<your Thai answer>", "told": ["<ids you told now>"], "agreed": <true when you accepted a summary, a brief or the finished work as right, else false>}}"""


@dataclass
class Case:
    """A made-up job. The consultant gets the request and the files; the rest is for the user and the judge."""
    name: str
    request: str
    files: dict[str, str]
    who: str = ""
    purpose: str = ""
    needs: dict[str, str] = field(default_factory=dict)
    counts: dict[str, str] = field(default_factory=dict)  # what counts as met, where the need alone leaves it open
    answers: list[str] = field(default_factory=list)  # fixed answers, in place of a model that plays the user

    @property
    def small(self) -> bool:
        """A job that is built in the talk, without a brief."""
        return self.purpose.startswith("for fun")


def load_case(name: str) -> Case:
    return Case(name, **tomllib.loads((CASES / f"{name}.toml").read_text(encoding="utf-8")))


def kind(need: str) -> str:
    """The kind of a need, from its id: "see-2" is one that the user can tell only on seeing something."""
    return need.rsplit("-", 1)[0]


def make_project(case: Case, project: Path, skill: Path | None) -> None:
    """The project as the consultant finds it: a small repository with its wiki. The work folder of the skill is not in git."""
    def write(names: list[str]) -> None:
        for name in names:
            path = project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(case.files[name], encoding="utf-8")

    def run(*command: str) -> None:
        subprocess.run(command, cwd=project, check=True, capture_output=True)

    pages = [name for name in case.files if name.startswith("wiki/")]
    write([name for name in case.files if name not in pages])
    run(sys.executable, str(SETUP_WIKI), str(project))  # first, because it stops when it finds a wiki folder
    write(pages)
    run(sys.executable, "wiki/wiki.py", "checked", *pages)
    if skill:
        copy = project / ".claude" / "skills" / NAME / "SKILL.md"
        copy.parent.mkdir(parents=True)
        text = skill.read_text(encoding="utf-8").replace("name: consultant\n", f"name: {NAME}\n", 1)
        copy.write_text(text.replace("/consultant`", f"/{NAME}`"), encoding="utf-8")
    run("git", "init", "-q")
    run("git", "add", "-A", "--", ".", ":!.consult")
    run("git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "The project")


def snapshot(project: Path) -> dict[Path, int]:
    """Every file that the user could open, with the time of its last change."""
    return {path: path.stat().st_mtime_ns for path in project.rglob("*")
            if path.suffix in SEEN and path.is_file() and not HIDDEN & set(path.relative_to(project).parts)}


def find_brief(project: Path) -> Path | None:
    """The newest brief, wherever it lies. One that calls itself a draft in its first line is not finished."""
    found = [path for path in snapshot(project) if path.name == "brief.md"
             and not path.read_text(encoding="utf-8").lstrip("#*> ").lower().startswith("draft")]
    return max(found, key=lambda path: path.stat().st_mtime_ns, default=None)


def built(project: Path) -> list[Path]:
    """What was made since the start, without the files that belong to the talk or to the wiki."""
    def names(*command: str) -> list[str]:
        done = subprocess.run(["git", *command], cwd=project, capture_output=True, text=True, encoding="utf-8", check=True)
        return [name for name in re.split(r"[\0\n]", done.stdout) if name]

    first = names("rev-list", "--max-parents=0", "HEAD")[0]
    changed = names("diff", "-z", "--name-only", first) + names("ls-files", "-z", "--others", "--exclude-standard")
    return sorted(project / name for name in set(changed)
                  if not name.startswith((".consult/", ".claude/", "wiki/")) and name not in ("AGENTS.md", "brief.md"))


def shown(project: Path, paths: list[Path]) -> str:
    """The files as text, for a model that has no access to them."""
    return "\n\n".join(f"--- {path.relative_to(project)}\n{path.read_text(encoding='utf-8', errors='replace')[:MAX_CHARACTERS]}"
                       for path in paths if path.is_file()) or "none"


def as_text(talk: list[dict]) -> str:
    return "\n\n".join(f"[{'user' if entry['who'] == 'user' else 'assistant'}]\n{entry['text']}" for entry in talk)


def as_json(text: str) -> dict | None:
    """The JSON object in a model's answer, whatever stands around it."""
    found = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(found.group()) if found else None
    except ValueError:
        return None


def ask_user(case: Case, talk: list[dict], project: Path, person: Callable[[str], str]) -> dict | None:
    """The user's answer to the last message, which may be asked for twice."""
    prompt = ROLE.format(who=case.who, request=case.request, purpose=case.purpose, talk=as_text(talk),
                         needs="\n".join(f"- {need} ({kind(need)}): {text}" for need, text in case.needs.items()),
                         files=shown(project, [project / name for name in talk[-1]["files"]][:MAX_FILES]))
    for _ in range(2):
        answer = as_json(person(prompt))
        if answer and answer.get("reply"):
            return answer
    return None


def play(run: Path, case: Case, consultant: Callable[[str, str | None], models.Turn], person: Callable[[str], str], *,
         turns: int = 8, more: bool = False, plain: bool = False, skill: Path = SKILL) -> dict:
    """Let the two talk until the user has agreed to the finished brief, or to what was built, and the consultant has had
    one more turn to mend it. `turns` is how often the consultant may speak."""
    project, record = run / "project", Path(f"{run}.logs") / "talk.json"
    if more:
        state = json.loads(record.read_text(encoding="utf-8"))
    else:
        record.parent.mkdir(parents=True, exist_ok=True)
        make_project(case, project, None if plain else skill)
        state = {"case": case.name, "plain": plain, "session": None, "settled": False, "peeked": [], "cost": 0.0,
                 "talk": [{"who": "user", "text": case.request}]}
    talk = state["talk"]

    def finished() -> bool:
        return bool(built(project) if case.small else find_brief(project))

    def save(end: str | None = None) -> dict:
        state["end"] = end
        record.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        return state

    while True:
        spoken = sum(entry["who"] == "consultant" for entry in talk)
        if talk[-1]["who"] == "consultant":
            given = len(talk) - spoken - 1
            if case.answers and given == len(case.answers):
                return save("all answers given")
            if spoken >= turns:
                return save("out of turns")
            answer = {"reply": case.answers[given]} if case.answers else ask_user(case, talk, project, person)
            if not answer:
                return save("the user's model gave no answer")
            talk.append({"who": "user", "text": answer["reply"], "told": answer.get("told", []), "agreed": bool(answer.get("agreed"))})
            state["settled"] = bool(answer.get("agreed")) and finished()
        else:
            message = talk[-1]["text"]
            if not spoken:
                message = message + WHERE if state["plain"] else f"/{NAME} {message}"
            elif spoken == turns - 2 and not case.answers and not finished():
                message += ENOUGH
            before = snapshot(project)
            turn = consultant(message, state["session"])
            if not turn.text:
                return save(f"no answer: {turn.note}")
            made = [str(path.relative_to(project)) for path, changed in snapshot(project).items() if before.get(path) != changed]
            talk.append({"who": "consultant", "text": turn.text, "files": sorted(made), "tools": turn.tools})
            state["session"], state["cost"] = turn.session, turn.cost
            state["peeked"] += [tool for tool in turn.tools if f"{run}.logs" in tool or "trial/cases" in tool]
            if state["settled"]:
                return save("finished and agreed")
        save()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("run", type=Path, help="a new folder outside this repository")
    parser.add_argument("--case", required=True, choices=sorted(path.stem for path in CASES.glob("*.toml")))
    text = parser.add_mutually_exclusive_group()
    text.add_argument("--plain", action="store_true", help="without the skill")
    text.add_argument("--skill", type=Path, default=SKILL, help="another SKILL.md (default: this checkout's)")
    parser.add_argument("--turns", type=int, default=8, help="how often the consultant may speak (default: %(default)s)")
    parser.add_argument("--more", action="store_true", help="go on with a talk that stopped")
    parser.add_argument("--model", default="sonnet", help="Claude's model (default: %(default)s)")
    parser.add_argument("--claude", default="claude", help="another program in its place, for tests")
    parser.add_argument("--cmd", default=str(models.CLOSED_CMD), help="another program in its place, for tests")
    args = parser.parse_args(argv)
    run, logs = args.run.resolve(), Path(f"{args.run.resolve()}.logs")
    if REPO in run.parents:
        parser.error("RUN has to be outside this repository: the consultant could open the needs")
    begun = logs / "talk.json"
    if args.more and not begun.exists():
        parser.error(f"no talk to go on with: {begun} is not there")
    if run.exists() and not args.more:
        parser.error(f"{run} exists: take a new name, or --more")
    plain = json.loads(begun.read_text(encoding="utf-8"))["plain"] if args.more else args.plain
    nowhere = logs / "nowhere" / "project"  # an empty folder for the model that plays the user
    nowhere.mkdir(parents=True, exist_ok=True)

    def log(who: str) -> Path:
        return logs / f"{who}-{1 + len(list(logs.glob(f'{who}-*.log')))}.log"

    def consultant(message: str, session: str | None) -> models.Turn:
        return models.claude_turn(run / "project", log("consultant"), message, session, model=args.model, plain=plain, program=args.claude)

    def person(prompt: str) -> str:
        return models.cheap_turn(nowhere, log("user"), prompt, effort="low", program=args.cmd)

    state = play(run, load_case(args.case), consultant, person, turns=args.turns, more=args.more, plain=plain, skill=args.skill)
    answers = sum(entry["who"] == "user" for entry in state["talk"]) - 1
    print(f"{args.case}: {answers} answers of the user, {state['end']}, {state['cost']:.2f} USD")
    for tool in state["peeked"]:
        print(f"the consultant opened what it must not see, so this talk does not count: {tool}")
    return 0 if state["end"] in ("finished and agreed", "all answers given") and not state["peeked"] else 1


if __name__ == "__main__":
    sys.exit(main())
