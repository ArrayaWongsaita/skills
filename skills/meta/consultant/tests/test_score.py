"""The judge is a stand-in: this checks what it is asked and what is made of its answer."""
import json

import pytest

import score
import talk

BRIEF = "# Brief\n\nNo-shows go to one in twenty. The look is that of `samples/desk.html`. How bands pay: `wiki/booking.md`.\n"


def answer(case, **other) -> str:
    """A judge's answer: every need is met, except for those named otherwise."""
    return json.dumps({need: {"verdict": other.get(need.replace("-", "_"), "met"), "quote": "one in twenty"} for need in case.needs})


class Judge:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def __call__(self, prompt):
        self.asked.append(prompt)
        return self.answers.pop(0)


@pytest.fixture
def a_run(tmp_path):
    """Make a run that is over, as talk.py leaves it."""

    def make(case_name: str, files: dict[str, str], name: str = "run"):
        case, run = talk.load_case(case_name), tmp_path / name
        talk.make_project(case, run / "project", talk.SKILL)
        for path, content in files.items():
            (run / "project" / path).parent.mkdir(parents=True, exist_ok=True)
            (run / "project" / path).write_text(content, encoding="utf-8")
        logs = tmp_path / f"{name}.logs"
        logs.mkdir()
        said = [{"who": "user", "text": case.request}, {"who": "consultant", "text": "เบี้ยวบ่อยแค่ไหน", "files": []}, {"who": "user", "text": "หนึ่งในห้า"}]
        (logs / "talk.json").write_text(json.dumps({"case": case_name, "plain": False, "cost": 0.5, "talk": said}), encoding="utf-8")
        return run, case

    return make


BOOKING = {".consult/no-show/brief.md": BRIEF, ".consult/no-show/samples/desk.html": "<p>สองห้องในจอเดียว</p>",
           ".consult/no-show/samples/dropped.html": "<p>แบบที่ไม่เอา</p>"}


def test_the_weights_are_shared_by_the_needs_of_a_kind():
    needs = {"say-1": False, "see-1": True, "see-2": False, "past-1": True, "conflict-1": False, "blind-1": False}
    assert score.weighted(needs) == pytest.approx(.51 / 2 + .07 / 2)
    assert score.weighted(dict.fromkeys(needs, True)) == pytest.approx(1)
    assert score.weighted({"say-1": True, "see-1": False}) == pytest.approx(.31 / .82)


def test_the_judge_gets_what_a_builder_gets_and_is_not_told_how_it_was_made(a_run):
    run, case = a_run("booking", BOOKING)
    judge = Judge(answer(case))
    score.judge(run, judge)
    prompt = judge.asked[0]
    for part in (*case.needs.values(), *case.counts.values(), BRIEF, "สองห้องในจอเดียว", "Customers pay at the desk", "หนึ่งในห้า"):
        assert part in prompt, part
    assert "แบบที่ไม่เอา" not in prompt
    assert "skill" not in prompt.lower() and "consultant" not in prompt.replace(".consult", "")


def test_what_was_built_stands_for_the_brief_of_a_small_job(a_run):
    run, case = a_run("receipts", {"tools/rename.py": "print('2569-03-05')\n"})
    judge = Judge(answer(case, see_1="broken"))
    found = score.judge(run, judge)
    assert "print('2569-03-05')" in judge.asked[0]
    assert found["see-1"]["verdict"] == "broken" and json.loads((run.parent / "run.logs" / "score.json").read_text(encoding="utf-8")) == found


def test_a_talk_without_a_result_meets_no_need_and_needs_no_judge(a_run):
    run, case = a_run("booking", {".consult/no-show/brief.md": "Draft: do not build from it yet\n"})
    found = score.judge(run, Judge())
    assert {verdict["verdict"] for verdict in found.values()} == {"missing"} and set(found) == set(case.needs)


def test_a_judge_that_leaves_something_out_is_asked_once_more_and_then_gives_no_score(a_run):
    run, case = a_run("booking", BOOKING)
    short, odd = json.loads(answer(case)), json.loads(answer(case))
    del short["see-6"]
    odd["see-6"]["verdict"] = "partly"
    assert score.judge(run, Judge(json.dumps(short), "no JSON")) is None
    assert score.judge(run, Judge(json.dumps(odd), "[]")) is None
    assert not (run.parent / "run.logs" / "score.json").exists()
    assert score.judge(run, Judge(json.dumps(short), answer(case)))["see-6"]["verdict"] == "met"


def test_the_table_marks_what_a_check_by_hand_changed(a_run, tmp_path, stand_in, capsys):
    run, case = a_run("booking", BOOKING)
    cmd = stand_in("cmd", f"event(type='result', subtype='success', finalText={answer(case, see_2='broken', see_6='missing')!r})")
    hand = tmp_path / "hand.json"
    hand.write_text(json.dumps({"run": {"see-2": True}}), encoding="utf-8")
    assert score.main([str(run), "--cmd", cmd]) == 0
    before = capsys.readouterr().out
    assert before.startswith("run  0.83  say 4/4  see 4/6  past 4/4  blind 2/2  |  1 answers of the user, 16 characters to read, 0.50 USD\n")
    assert score.main([str(run), "--hand", str(hand), "--cmd", "no such program: the score is there already"]) == 0
    after = capsys.readouterr().out
    assert after.startswith("run  0.92  say 4/4  see 5/6")
    assert [line.split()[:4] for line in after.splitlines() if "by hand" in line] == [["see-2", "met", "(by", "hand)"]]


def test_a_run_without_a_score_is_named_and_the_others_are_shown(a_run, stand_in, capsys):
    good, case = a_run("booking", {}, "good")
    bad, _ = a_run("booking", BOOKING, "bad")
    assert score.main([str(bad), str(good), "--cmd", stand_in("cmd", "sys.exit(1)")]) == 1
    printed = capsys.readouterr().out
    assert "bad  no score: the judge gave no complete answer" in printed and "good  0.00" in printed
