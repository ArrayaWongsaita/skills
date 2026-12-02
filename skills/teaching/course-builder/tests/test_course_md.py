import pytest

import course_md

COURSE = """# Testing basics

Learner: writes React, never tested
Goal: tests a small component alone
Stack: TypeScript, pnpm, a test runner

## Playground

Chapters folder: lessons
Install: pnpm install
Setup check: pnpm test setup-check
Run chapter: pnpm test {folder}

## Outline

| NN | slug | title | practises | builds on | under test | status |
|---|---|---|---|---|---|---|
| 01 | first-render | First render | render, getByText | – | Hello.tsx | pilot |
| 02 | by-role | Find by role | getByRole | 01 | Greeting.tsx | outline |
"""


def test_parse_reads_the_commands_and_every_row():
    course = course_md.parse(COURSE)
    assert course.chapters_dir == "lessons"
    assert course.commands == {"install": "pnpm install", "setup": "pnpm test setup-check", "chapter": "pnpm test {folder}"}
    assert [c.nn for c in course.chapters] == ["01", "02"]
    assert course.chapters[0].status == "pilot" and course.chapters[1].builds_on == "01"


def test_chapter_command_fills_the_placeholders():
    course = course_md.parse(COURSE.replace("pnpm test {folder}", "run {folder} {nn} {slug}"))
    assert course_md.chapter_command(course, course.chapters[0]) == "run lessons/01-first-render 01 first-render"


def test_an_unknown_status_names_the_row():
    with pytest.raises(course_md.CourseError, match=r"02.*done-ish|done-ish.*02"):
        course_md.parse(COURSE.replace("| Greeting.tsx | outline |", "| Greeting.tsx | done-ish |"))


def test_a_missing_command_is_named():
    with pytest.raises(course_md.CourseError, match="Run chapter"):
        course_md.parse(COURSE.replace("Run chapter: pnpm test {folder}\n", ""))


def test_a_slug_that_is_not_lowercase_hyphens_is_refused():
    with pytest.raises(course_md.CourseError, match="By Role"):
        course_md.parse(COURSE.replace("| by-role |", "| By Role |"))


def test_set_status_changes_only_that_cell(tmp_path):
    (tmp_path / "course.md").write_text(COURSE, encoding="utf-8")
    course_md.set_status(tmp_path, "02", "building")
    after = (tmp_path / "course.md").read_text(encoding="utf-8")
    changed = [(a, b) for a, b in zip(COURSE.splitlines(), after.splitlines()) if a != b]
    assert changed == [("| 02 | by-role | Find by role | getByRole | 01 | Greeting.tsx | outline |", "| 02 | by-role | Find by role | getByRole | 01 | Greeting.tsx | building |")]
    assert course_md.read(tmp_path).chapters[1].status == "building"


def test_set_status_refuses_an_unknown_chapter_or_status(tmp_path):
    (tmp_path / "course.md").write_text(COURSE, encoding="utf-8")
    with pytest.raises(course_md.CourseError, match="09"):
        course_md.set_status(tmp_path, "09", "done")
    with pytest.raises(course_md.CourseError, match="finished"):
        course_md.set_status(tmp_path, "01", "finished")


def test_chapter_command_leaves_shell_variables_alone():
    course = course_md.parse(COURSE.replace("pnpm test {folder}", "PORT=${PLAYGROUND_PORT} run {folder} {nn}"))
    assert course_md.chapter_command(course, course.chapters[0]) == "PORT=${PLAYGROUND_PORT} run lessons/01-first-render 01"


def test_run_all_is_optional():
    assert "all" not in course_md.parse(COURSE).commands
    course = course_md.parse(COURSE.replace("Run chapter:", "Run all: pnpm test\nRun chapter:"))
    assert course.commands["all"] == "pnpm test"


def test_a_step_3_placeholder_is_not_a_command_the_scripts_run():
    course = course_md.parse(COURSE.replace("Install: pnpm install", "Install: (Step 3)"))
    with pytest.raises(course_md.CourseError, match=r"Install.*\(Step 3\).*not recorded"):
        course_md.require_commands(course)
    course_md.require_commands(course_md.parse(COURSE))


# ---- the files column and the pilot -------------------------------------------------------------------------

WITH_FILES = COURSE.replace("| under test | status |", "| under test | files | status |").replace("|---|---|---|---|---|---|---|", "|---|---|---|---|---|---|---|---|").replace(
    "| Hello.tsx | pilot |", "| Hello.tsx | 1 | pilot |").replace("| Greeting.tsx | outline |", "| Greeting.tsx | 2: server and client | outline |")


def test_a_chapter_has_one_file_unless_its_row_says_otherwise():
    course = course_md.parse(COURSE)
    assert [(c.files, c.files_reason) for c in course.chapters] == [(1, ""), (1, "")]
    course = course_md.parse(WITH_FILES)
    assert [(c.files, c.files_reason) for c in course.chapters] == [(1, ""), (2, "server and client")]
    assert course.chapters[1].status == "outline"


def test_more_than_one_file_needs_a_reason_and_at_most_three_are_allowed():
    with pytest.raises(course_md.CourseError, match=r"02.*reason|reason.*02"):
        course_md.parse(WITH_FILES.replace("2: server and client", "2"))
    with pytest.raises(course_md.CourseError, match=r"02.*(1|3)"):
        course_md.parse(WITH_FILES.replace("2: server and client", "4: too many"))
    with pytest.raises(course_md.CourseError, match="02"):
        course_md.parse(WITH_FILES.replace("2: server and client", "many"))


def test_set_status_works_with_the_files_column(tmp_path):
    (tmp_path / "course.md").write_text(WITH_FILES, encoding="utf-8")
    course_md.set_status(tmp_path, "02", "building")
    after = course_md.read(tmp_path)
    assert after.chapters[1].status == "building" and after.chapters[1].files == 2


FOUR = COURSE.replace("| 02 | by-role | Find by role | getByRole | 01 | Greeting.tsx | outline |", "\n".join([
    "| 02 | by-role | Find by role | getByRole | 01 | Greeting.tsx | outline |",
    "| 03 | by-name | Find by name | getByLabelText | 01, 02 | Form.tsx | outline |",
    "| 04 | by-text | Find by text | getByText | 03 | Note.tsx | outline |",
]))


def test_the_pilot_is_the_first_three_chapters_unless_course_md_says_otherwise():
    assert course_md.parse(COURSE).pilot == ("01", "02")  # fewer than three: all of them
    assert course_md.parse(FOUR).pilot == ("01", "02", "03")


def test_a_pilot_line_names_the_chapters_by_range_or_list():
    for line in ("Pilot: 01–04", "Pilot: 01-04", "Pilot: 01, 02, 03, 04"):
        assert course_md.parse(FOUR.replace("Learner:", f"{line}\nLearner:")).pilot == ("01", "02", "03", "04")


def test_a_pilot_must_exist_and_be_closed_under_builds_on():
    with pytest.raises(course_md.CourseError, match="09"):
        course_md.parse(FOUR.replace("Learner:", "Pilot: 01–02, 09\nLearner:"))
    with pytest.raises(course_md.CourseError, match=r"04.*03|03.*04"):
        course_md.parse(FOUR.replace("Learner:", "Pilot: 01, 02, 04\nLearner:"))


def test_the_pilot_is_not_finished_until_pattern_md_says_final_and_every_pilot_chapter_is_done(tmp_path):
    (tmp_path / "course.md").write_text(FOUR, encoding="utf-8")
    assert course_md.pilot_state(tmp_path) == {"pilot": ["01", "02", "03"], "next": "01", "final": False}
    for nn in ("01", "02"):
        course_md.set_status(tmp_path, nn, "done")
    assert course_md.pilot_state(tmp_path)["next"] == "03"
    course_md.set_status(tmp_path, "03", "done")
    assert course_md.pilot_state(tmp_path) == {"pilot": ["01", "02", "03"], "next": None, "final": False}  # no pattern.md yet
    (tmp_path / "pattern.md").write_text("# Pattern\n\nStatus: draft\n", encoding="utf-8")
    assert course_md.pilot_state(tmp_path)["final"] is False
    (tmp_path / "pattern.md").write_text("# Pattern\n\nStatus: final\n", encoding="utf-8")
    assert course_md.pilot_state(tmp_path)["final"] is True


def test_the_command_line_prints_the_pilot_state(tmp_path, capsys):
    (tmp_path / "course.md").write_text(FOUR, encoding="utf-8")
    assert course_md.main([str(tmp_path), "--pilot"]) == 0
    assert '"next": "01"' in capsys.readouterr().out


WITH_KIND = COURSE.replace("| status |\n|---|---|---|---|---|---|---|", "| kind | status |\n|---|---|---|---|---|---|---|---|").replace(
    "| Hello.tsx | pilot |", "| Hello.tsx | practice | pilot |").replace("| Greeting.tsx | outline |", "| – | concept | outline |")
WITH_FILES_AND_KIND = WITH_KIND.replace("| kind | status |\n|---|---|---|---|---|---|---|---|", "| files | kind | status |\n|---|---|---|---|---|---|---|---|---|").replace(
    "| practice | pilot |", "| 1 | practice | pilot |").replace("| concept | outline |", "| | concept | outline |")


def test_kind_column_is_read():
    course = course_md.parse(WITH_KIND)
    assert [c.kind for c in course.chapters] == ["practice", "concept"]
    assert course.chapters[1].status == "outline" and course.chapters[1].under_test == "–"


def test_a_table_without_kind_is_all_practice():
    assert [c.kind for c in course_md.parse(COURSE).chapters] == ["practice", "practice"]
    assert [c.kind for c in course_md.parse(WITH_FILES).chapters] == ["practice", "practice"]


def test_files_and_kind_columns_may_come_together():
    course = course_md.parse(WITH_FILES_AND_KIND)
    assert [(c.kind, c.files) for c in course.chapters] == [("practice", 1), ("concept", 1)]


def test_a_concept_row_with_a_files_cell_is_an_error():
    with pytest.raises(course_md.CourseError, match=r"02.*files|files.*02"):
        course_md.parse(WITH_FILES_AND_KIND.replace("| | concept |", "| 2: why | concept |"))


def test_an_unknown_kind_is_an_error():
    with pytest.raises(course_md.CourseError, match=r"02.*kind|kind.*02"):
        course_md.parse(WITH_KIND.replace("| concept |", "| reading |"))


def test_set_status_works_with_the_kind_column(tmp_path):
    (tmp_path / "course.md").write_text(WITH_FILES_AND_KIND, encoding="utf-8")
    course_md.set_status(tmp_path, "02", "done")
    after = course_md.read(tmp_path)
    assert after.chapters[1].status == "done" and after.chapters[1].kind == "concept"


def test_course_practice_lists_only_practice_chapters():
    assert [c.nn for c in course_md.parse(WITH_KIND).practice()] == ["01"]


def test_a_course_of_only_concept_chapters_has_a_pilot_state(tmp_path):
    only = WITH_KIND.replace("| practice | pilot |", "| concept | pilot |")
    (tmp_path / "course.md").write_text(only, encoding="utf-8")
    assert course_md.pilot_state(tmp_path)["next"] == "01"


def test_a_dash_in_the_files_cell_of_a_concept_row_means_empty():
    dashed = WITH_FILES_AND_KIND.replace("| | concept | outline |", "| – | concept | outline |")
    assert "| – | concept | outline |" in dashed
    chapter = course_md.parse(dashed).chapters[1]
    assert chapter.kind == "concept" and chapter.files == 1
