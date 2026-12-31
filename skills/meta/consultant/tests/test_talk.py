"""Talks with stand-ins in the place of both models: this checks the script, not how well anybody talks."""
import json
import os
import re
import subprocess
import sys

import pytest

import models
import talk
from conftest import SKILL_DIR

JOBS = ("booking", "lesson", "receipts")
DRAFT = "Draft: do not build from it yet\n\n# Fewer no-shows\n"
YES = {"reply": "โอเค", "told": [], "agreed": True}
NO = {"reply": "ขอดูตัวอย่างก่อน", "told": ["say-1"], "agreed": False}


class Consultant:
    """Gives the next of its answers: a text and the files that go with it. An empty text is no answer."""

    def __init__(self, run, *answers):
        self.run, self.answers, self.heard, self.tools = run, list(answers), [], []

    def __call__(self, message, session):
        self.heard.append((message, session))
        text, files = self.answers.pop(0)
        for name, content in files.items():
            path = self.run / "project" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return models.Turn(text, "s-1", "" if text else "you have hit your limit", self.tools, 0.1 * len(self.heard))


class Person:
    """The model that plays the user: gives the next of its answers, and the last one again and again."""

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def __call__(self, prompt):
        self.asked.append(prompt)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        return answer if isinstance(answer, str) else f"Here it is:\n{json.dumps(answer, ensure_ascii=False)}"


@pytest.fixture
def run(tmp_path):
    return tmp_path / "run"


@pytest.mark.parametrize("name", [*JOBS, "closing"])
def test_every_job_is_complete_and_starts_with_a_clean_wiki(name, run):
    case = talk.load_case(name)
    assert {talk.kind(need) for need in case.needs} <= {"say", "see", "past", "conflict", "blind"}
    assert set(case.counts) <= set(case.needs)
    assert bool(case.answers) != bool(case.needs and case.who and case.purpose)
    talk.make_project(case, run / "project", talk.SKILL)
    check = subprocess.run([sys.executable, "wiki/wiki.py", "check"], cwd=run / "project", capture_output=True, text=True)
    assert check.stdout.startswith("ok"), check.stdout


def test_the_needs_reach_the_user_and_never_the_consultant(run):
    case = talk.load_case("booking")
    consultant, person = Consultant(run, ("อยากได้อะไร", {}), ("แบบนี้ไหม", {})), Person(NO)
    talk.play(run, case, consultant, person, turns=2)
    seen = "\n".join([m for m, _ in consultant.heard] + [p.read_text(encoding="utf-8", errors="replace") for p in (run / "project").rglob("*") if p.is_file()])
    for need, text in case.needs.items():
        assert text in person.asked[0], need
        assert text not in seen, need
    assert case.request in consultant.heard[0][0]


def test_the_skill_is_called_by_a_name_that_no_installed_copy_has(run):
    consultant = Consultant(run, ("อยากได้อะไร", {}))
    talk.play(run, talk.load_case("booking"), consultant, Person(NO), turns=1)
    assert consultant.heard[0][0].startswith("/consultant-trial ")
    copied = [p for p in (run / "project" / ".claude").rglob("*") if p.is_file()]
    assert [p.name for p in copied] == ["SKILL.md"]
    text = copied[0].read_text(encoding="utf-8")
    assert re.search(r"^name: consultant-trial$", text, re.M)
    assert set(re.findall(r"/consultant[\w-]*", text)) == {"/consultant-trial"}  # or the consultant reports the other name as a fault


def test_an_earlier_text_can_be_played_to_compare_with_this_one(run, stand_in, tmp_path):
    earlier = tmp_path / "earlier.md"
    earlier.write_text("---\nname: consultant\n---\n\nAn earlier text.\n", encoding="utf-8")
    claude = stand_in("claude", "event(type='result', subtype='success', result='รายการนี้', session_id='s-1')")
    assert talk.main([str(run), "--case", "closing", "--skill", str(earlier), "--claude", claude]) == 0
    copy = run / "project" / ".claude" / "skills" / "consultant-trial" / "SKILL.md"
    assert copy.read_text(encoding="utf-8") == "---\nname: consultant-trial\n---\n\nAn earlier text.\n"


def test_without_the_skill_the_same_request_says_only_where_the_brief_goes(run):
    consultant = Consultant(run, ("อยากได้อะไร", {}))
    talk.play(run, talk.load_case("booking"), consultant, Person(NO), turns=1, plain=True)
    first = consultant.heard[0][0]
    assert first.startswith(talk.load_case("booking").request) and "`brief.md`" in first and "/consultant" not in first
    assert not (run / "project" / ".claude").exists()


def test_the_user_can_open_what_was_made_in_the_last_turn_only(run):
    sample = {".consult/no-show/samples/three.html": "<p>แบบที่หนึ่ง</p>"}
    person = Person(NO)
    talk.play(run, talk.load_case("booking"), Consultant(run, ("ดูนี่", sample), ("แล้วนี่ล่ะ", {}), ("จบ", {})), person, turns=3)
    assert "แบบที่หนึ่ง" in person.asked[0] and "แบบที่หนึ่ง" not in person.asked[1]


def test_the_user_opens_four_files_at_most_and_the_beginning_of_a_long_one(run):
    pages = {f"{n}.html": f"<p>หน้า {n}</p>{'x' * talk.MAX_CHARACTERS}ท้ายหน้า" for n in range(6)}
    person = Person(NO)
    talk.play(run, talk.load_case("booking"), Consultant(run, ("ดูนี่", pages), ("จบ", {})), person, turns=2)
    assert [f"หน้า {n}" in person.asked[0] for n in range(6)] == [True] * 4 + [False] * 2 and "ท้ายหน้า" not in person.asked[0]


def test_the_newest_finished_brief_is_found_in_the_folder_of_the_job_and_a_draft_is_none(run):
    first_line = re.search(r'Its first line is "([^"]+)"', (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")).group(1)
    brief = run / "project" / ".consult" / "no-show" / "brief.md"
    brief.parent.mkdir(parents=True)
    for line in (first_line, f"# {first_line}", f"**{first_line}**"):
        brief.write_text(f"{line}\n\n# Brief\n", encoding="utf-8")
        assert talk.find_brief(run / "project") is None, line
    brief.write_text("# Brief\n\nThe draft of the poster is in `samples/`.\n", encoding="utf-8")
    older = run / "project" / "brief.md"
    older.write_text("# The job before\n", encoding="utf-8")
    os.utime(older, (0, 0))
    assert talk.find_brief(run / "project") == brief


def test_a_talk_ends_after_the_yes_to_the_finished_brief_and_one_turn_to_mend_it(run):
    path = ".consult/no-show/brief.md"
    consultant = Consultant(run, ("ร่าง", {path: DRAFT}), ("สรุปว่า", {}), ("เสร็จแล้ว", {path: "# Brief\n"}), ("แก้แล้ว", {path: "# Brief 2\n"}), ("เกินมา", {}))
    state = talk.play(run, talk.load_case("booking"), consultant, Person(YES))
    assert state["end"] == "finished and agreed" and len(consultant.heard) == 4
    assert json.loads((run.parent / "run.logs" / "talk.json").read_text(encoding="utf-8")) == state


def test_a_small_job_ends_when_it_was_built_and_seen(run):
    fun = {"AGENTS.md": "# Shop tools\n\nFor fun: quick is better than complete.\n"}  # noted while they talk, and nothing is built yet
    consultant = Consultant(run, ("ชื่อไฟล์แบบนี้ไหม", fun), ("ทำแล้ว", {"tools/rename.py": "print(1)\n"}), ("แก้แล้ว", {}), ("เกินมา", {}))
    state = talk.play(run, talk.load_case("receipts"), consultant, Person(YES))
    assert state["end"] == "finished and agreed" and len(consultant.heard) == 3
    assert talk.built(run / "project") == [run / "project" / "tools" / "rename.py"]


def test_a_file_beside_the_brief_does_not_finish_work_that_is_for_real(run):
    consultant = Consultant(run, *[("ดูนี่", {"mock.html": f"<p>{n}</p>"}) for n in range(3)])
    assert talk.play(run, talk.load_case("booking"), consultant, Person(YES), turns=3)["end"] == "out of turns"


def test_the_user_calls_for_the_brief_when_two_turns_are_left(run):
    consultant = Consultant(run, *[("คำถาม", {}) for _ in range(4)])
    talk.play(run, talk.load_case("booking"), consultant, Person(NO), turns=4)
    assert ["สรุป" in message for message, _ in consultant.heard] == [False, False, True, False]
    other = run.with_name("other")
    consultant = Consultant(other, ("เสร็จแล้ว", {".consult/no-show/brief.md": "# Brief\n"}), *[("คำถาม", {}) for _ in range(3)])
    talk.play(other, talk.load_case("booking"), consultant, Person(NO), turns=4)
    assert not any("สรุป" in message for message, _ in consultant.heard)


def test_no_answer_keeps_the_talk_and_it_goes_on_from_there(run):
    case, consultant = talk.load_case("booking"), Consultant(run, ("อยากได้อะไร", {}), ("", {}), ("ต่อเลย", {}))
    state = talk.play(run, case, consultant, Person(NO), turns=2)
    assert "hit your limit" in state["end"] and [t["who"] for t in state["talk"]] == ["user", "consultant", "user"]
    state = talk.play(run, case, consultant, Person(NO), turns=2, more=True)
    assert state["end"] == "out of turns" and consultant.heard[1] == consultant.heard[2] == (NO["reply"], "s-1")


def test_a_talk_that_is_cut_off_keeps_every_message_until_then(run):
    with pytest.raises(IndexError):  # the stand-in has no second answer
        talk.play(run, talk.load_case("booking"), Consultant(run, ("อยากได้อะไร", {})), Person(NO), turns=2)
    kept = json.loads((run.parent / "run.logs" / "talk.json").read_text(encoding="utf-8"))
    assert [entry["who"] for entry in kept["talk"]] == ["user", "consultant", "user"]


def test_a_talk_that_ran_out_of_turns_goes_on_with_the_users_answer(run):
    case, person = talk.load_case("booking"), Person(NO)
    consultant = Consultant(run, ("ดูนี่", {"a.html": "<p>หนึ่ง</p>"}), ("จบ", {}))
    talk.play(run, case, consultant, person, turns=1)
    assert person.asked == []
    talk.play(run, case, consultant, person, turns=2, more=True)
    assert "หนึ่ง" in person.asked[0] and consultant.heard[1][0].startswith(NO["reply"])


def test_an_answer_that_is_no_json_is_asked_for_once_more(run):
    case, consultant = talk.load_case("booking"), Consultant(run, ("อยากได้อะไร", {}), ("จบ", {}))
    assert talk.play(run, case, consultant, Person("ไม่ใช่ JSON", NO), turns=2)["end"] == "out of turns"
    other = run.with_name("other")
    state = talk.play(other, case, Consultant(other, ("อยากได้อะไร", {})), Person("ไม่ใช่ JSON"), turns=2)
    assert state["end"] == "the user's model gave no answer"


def test_fixed_answers_need_no_model_for_the_user(run):
    case, person = talk.load_case("closing"), Person(YES)
    consultant = Consultant(run, ("รายการนี้", {}), ("เขียนแล้ว", {}))
    state = talk.play(run, case, consultant, person)
    assert state["end"] == "all answers given" and person.asked == []
    assert [message for message, _ in consultant.heard] == [f"/consultant-trial {case.request}", *case.answers]
    tracked = subprocess.run(["git", "ls-files"], cwd=run / "project", capture_output=True, text=True).stdout
    assert "src/remind.py" in tracked and ".consult" not in tracked


def test_a_talk_in_which_the_consultant_opened_the_needs_does_not_count(run, stand_in, capsys):
    opened = [f"{run}.logs/user-1.log.prompt", str(talk.CASES / "closing.toml"), f"{run}/project/wiki/booking.md"]
    claude = stand_in("claude", f"""
        event(type='assistant', message={{'content': [{{'type': 'tool_use', 'name': 'Read', 'input': {{'file_path': path}}}} for path in {opened}]}})
        event(type='result', subtype='success', result='รายการนี้', session_id='s-1')
    """)
    assert talk.main([str(run), "--case", "closing", "--turns", "2", "--claude", claude]) == 1
    printed = capsys.readouterr().out
    assert "all answers given" in printed and printed.count("does not count") == 4  # two files, in each of two turns
    assert not re.search(r"does not count: Read .*wiki/booking.md", printed)


def test_a_run_beside_the_needs_or_over_another_run_is_refused(run, capsys):
    for folder, why in ((SKILL_DIR / "evals" / "run", "outside this repository"), (run, "take a new name")):
        run.mkdir(exist_ok=True)
        with pytest.raises(SystemExit) as stop:
            talk.main([str(folder), "--case", "booking"])
        assert stop.value.code == 2 and why in capsys.readouterr().err


def test_going_on_needs_a_talk_that_was_begun(run, capsys):
    run.mkdir()
    with pytest.raises(SystemExit) as stop:
        talk.main([str(run), "--case", "booking", "--more"])
    assert stop.value.code == 2 and "no talk to go on with" in capsys.readouterr().err


def test_the_whole_script_with_both_command_lines_replaced(run, stand_in, capsys):
    claude = stand_in("claude", """
        turn = 2 if '--resume' in argv else 1
        if turn == 2: Path('tools/rename.py').write_text('print(1)')
        event(type='result', subtype='success', result=f'ข้อความที่ {turn}', session_id='s-1', total_cost_usd=0.25)
    """)
    cmd = stand_in("cmd", """
        event(type='event', event={'type': 'run_start', 'sessionId': 'c-1'})
        event(type='result', subtype='success', finalText=json.dumps({'reply': 'เอาเลย', 'told': [], 'agreed': True}))
    """)
    assert talk.main([str(run), "--case", "receipts", "--claude", claude, "--cmd", cmd]) == 0
    assert capsys.readouterr().out.strip() == "receipts: 2 answers of the user, finished and agreed, 0.25 USD"
    logs = run.parent / "run.logs"
    assert {"talk.json", "consultant-1.log", "consultant-3.log", "user-1.log", "user-2.log"} <= {p.name for p in logs.iterdir()}


def test_a_talk_without_the_skill_stays_one_when_it_goes_on(run, stand_in):
    claude = stand_in("claude", """
        Path(f'../call-{len(list(Path("..").glob("call-*")))}').write_text(' '.join(argv))
        event(type='result', subtype='success', result='คำถาม', session_id='s-1')
    """)
    cmd = stand_in("cmd", f"event(type='result', subtype='success', finalText={json.dumps(json.dumps(NO))})")
    for turns, more in (("1", []), ("2", ["--more"])):
        talk.main([str(run), "--case", "booking", "--turns", turns, "--claude", claude, "--cmd", cmd, *(more or ["--plain"])])
    calls = [path.read_text(encoding="utf-8") for path in sorted(run.glob("call-*"))]
    assert len(calls) == 2 and all("--settings" in call for call in calls)
