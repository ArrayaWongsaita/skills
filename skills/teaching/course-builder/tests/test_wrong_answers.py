import pytest
from conftest import EXERCISE, SOLVED, git

import wrong_answers


def stage(course_dir, nn="02", folder="02-second"):
    for branch, text in (("main", EXERCISE.format(nn=nn)), ("solutions", SOLVED.format(nn=nn))):
        target = course_dir / "units" / nn / branch / "lessons" / folder
        target.mkdir(parents=True, exist_ok=True)
        (target / "thing.test.ts").write_text(text, encoding="utf-8")


def wrong(course_dir, name, text, nn="02", folder="02-second"):
    target = course_dir / "units" / nn / "wrong" / name / "lessons" / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / "thing.test.ts").write_text(text, encoding="utf-8")


def three_wrong(course_dir, first="w1"):
    for name in (first, "w2", "w3"):
        wrong(course_dir, name, "FAIL\n")


def test_a_wrong_answer_the_run_rejects_is_reported_ok_and_its_output_is_saved(git_playground):
    stage(git_playground)
    wrong(git_playground, "typed-the-answer", "// ข้อ 1: แรก\n// แนวทาง: ลอง\nFAIL typed value\n// 👉 เขียนตรงนี้\n")
    wrong(git_playground, "w2", "FAIL\n")
    wrong(git_playground, "w3", "FAIL\n")
    lines, problems = wrong_answers.check(git_playground, "02")
    assert problems == []
    assert any("typed-the-answer" in line and "fails" in line for line in lines)
    saved = (git_playground / "units" / "02" / "wrong-runs" / "typed-the-answer.txt").read_text(encoding="utf-8")
    assert "failing: ['thing.test.ts']" in saved


def test_a_wrong_answer_the_run_accepts_is_a_problem_naming_it(git_playground):
    stage(git_playground)
    wrong(git_playground, "let-instead-of-const", "// ข้อ 1: แรก\n// แนวทาง: ลอง\nexport let x = 1;\n// 👉 เขียนตรงนี้\n")
    wrong(git_playground, "w2", "FAIL\n")
    wrong(git_playground, "w3", "FAIL\n")
    _, problems = wrong_answers.check(git_playground, "02")
    assert len(problems) == 1
    assert "let-instead-of-const" in problems[0] and "passes" in problems[0] and "does not catch" in problems[0]


def test_none_at_all_is_a_problem(git_playground):
    stage(git_playground)
    _, problems = wrong_answers.check(git_playground, "02")
    assert len(problems) == 1 and "1 exercise" in problems[0] and "0 wrong" in problems[0]


def test_fewer_than_three_wrong_answers_is_a_problem_even_for_one_exercise(git_playground):
    # One exercise needs one wrong answer by the per-exercise rule; the floor of three makes the classic mistakes be written.
    stage(git_playground)
    wrong(git_playground, "w1", "FAIL\n")
    wrong(git_playground, "w2", "FAIL\n")
    _, problems = wrong_answers.check(git_playground, "02")
    assert len(problems) == 1 and "at least 3" in problems[0] and "2 wrong" in problems[0]


def test_the_unit_is_run_unapplied_and_the_playground_is_left_alone(git_playground):
    stage(git_playground)
    three_wrong(git_playground)
    repo = git_playground / "playground"
    heads = (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions"))
    wrong_answers.check(git_playground, "02")
    assert (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions")) == heads
    assert git(repo, "status", "--porcelain") == ""
    assert not (repo / "lessons" / "02-second").exists()


def test_each_wrong_answer_is_tried_on_the_chapter_as_the_worker_wrote_it(git_playground):
    # A wrong answer that replaces the file must not leak into the next one: the second passes the run, so it is a problem.
    stage(git_playground)
    wrong(git_playground, "a-fails", "FAIL\n")
    wrong(git_playground, "a2-fails", "FAIL\n")
    wrong(git_playground, "b-passes", "// nothing wrong here\n")
    _, problems = wrong_answers.check(git_playground, "02")
    assert len(problems) == 1 and "b-passes" in problems[0]


def test_a_missing_unit_is_named(git_playground):
    with pytest.raises(wrong_answers.WrongAnswersError, match="units/02/main"):
        wrong_answers.check(git_playground, "02")


def test_the_command_line_exits_1_on_a_problem_and_0_when_every_wrong_answer_fails(git_playground, capsys):
    stage(git_playground)
    assert wrong_answers.main([str(git_playground), "02"]) == 1
    three_wrong(git_playground)
    assert wrong_answers.main([str(git_playground), "02"]) == 0
    assert "ok" in capsys.readouterr().out


def test_a_concept_chapter_has_no_wrong_answers_to_try(git_playground):
    from conftest import COURSE_MD
    text = COURSE_MD.replace("| status |\n|---|---|---|---|---|---|---|", "| kind | status |\n|---|---|---|---|---|---|---|---|").replace(
        "| thing.ts | pilot |", "| thing.ts | practice | pilot |").replace("| other.ts | outline |", "| – | concept | building |")
    (git_playground / "course.md").write_text(text, encoding="utf-8")
    lines, problems = wrong_answers.check(git_playground, "02")
    assert problems == [] and any("concept" in line for line in lines)
