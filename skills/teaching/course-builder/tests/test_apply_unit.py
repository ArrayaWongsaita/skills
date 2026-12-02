import pytest
from conftest import EXERCISE, SOLVED, git

import apply_unit
import course_md


def stage(course_dir, nn="02", folder="02-second", main_text=None, solved_text=None):
    unit = course_dir / "units" / nn
    for branch, text in (("main", main_text or EXERCISE.format(nn=nn)), ("solutions", solved_text or SOLVED.format(nn=nn))):
        target = unit / branch / "lessons" / folder
        target.mkdir(parents=True, exist_ok=True)
        (target / "thing.test.ts").write_text(text, encoding="utf-8")


def show(repo, branch, path):
    return git(repo, "show", f"{branch}:{path}")


def test_apply_commits_a_unit_on_both_branches_and_marks_it_review(git_playground):
    stage(git_playground)
    assert apply_unit.apply(git_playground, "02") == "committed"
    repo = git_playground / "playground"
    assert "👉" in show(repo, "main", "lessons/02-second/thing.test.ts")
    assert "👉" not in show(repo, "solutions", "lessons/02-second/thing.test.ts")
    assert course_md.read(git_playground).chapter("02").status == "review"
    assert git(repo, "log", "-1", "--format=%s", "main") == "feat: chapter 02 second"


def test_a_unit_whose_solution_fails_commits_nothing(git_playground):
    repo = git_playground / "playground"
    heads = (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions"))
    stage(git_playground, solved_text="// ข้อ 1: แรก\n// แนวทาง: x\nFAIL\n")
    with pytest.raises(apply_unit.ApplyError, match="run-failed"):
        apply_unit.apply(git_playground, "02")
    assert (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions")) == heads
    assert course_md.read(git_playground).chapter("02").status == "outline"


def test_a_unit_with_a_broken_exercise_shape_commits_nothing(git_playground):
    repo = git_playground / "playground"
    head = git(repo, "rev-parse", "main")
    stage(git_playground, main_text="// ข้อ 1: แรก\ntest.todo('x');\n")
    with pytest.raises(apply_unit.ApplyError, match="exercise-shape"):
        apply_unit.apply(git_playground, "02")
    assert git(repo, "rev-parse", "main") == head


def test_applying_the_same_unit_twice_commits_once(git_playground):
    stage(git_playground)
    apply_unit.apply(git_playground, "02")
    repo = git_playground / "playground"
    head = git(repo, "rev-parse", "main")
    assert apply_unit.apply(git_playground, "02") == "unchanged"
    assert git(repo, "rev-parse", "main") == head


def test_apply_leaves_the_users_working_tree_alone(git_playground):
    repo = git_playground / "playground"
    readme = repo / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "my note\n", encoding="utf-8")
    stage(git_playground)
    apply_unit.apply(git_playground, "02")
    assert readme.read_text(encoding="utf-8").endswith("my note\n")
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"


def test_a_missing_unit_folder_is_named(git_playground):
    with pytest.raises(apply_unit.ApplyError, match="units/02/main"):
        apply_unit.apply(git_playground, "02")


def test_the_users_checkout_moves_forward_and_stays_clean(git_playground):
    repo = git_playground / "playground"
    stage(git_playground)
    apply_unit.apply(git_playground, "02")
    assert git(repo, "status", "--porcelain") == ""
    assert (repo / "lessons" / "02-second" / "thing.test.ts").is_file()


def test_a_unit_that_changes_a_file_the_user_is_editing_commits_nothing(git_playground):
    repo = git_playground / "playground"
    heads = (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions"))
    readme = repo / "README.md"
    readme.write_text("my own edit\n", encoding="utf-8")
    stage(git_playground)
    for branch in ("main", "solutions"):
        (git_playground / "units" / "02" / branch / "README.md").write_text("| 01 | `01-first` |\n| 02 | `02-second` |\nnew row\n", encoding="utf-8")
    with pytest.raises(apply_unit.ApplyError, match=r"nothing was committed.*uncommitted changes.*README\.md"):
        apply_unit.apply(git_playground, "02")
    assert (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions")) == heads
    assert readme.read_text(encoding="utf-8") == "my own edit\n"


def test_check_only_runs_everything_and_commits_nothing(git_playground, capsys):
    repo = git_playground / "playground"
    heads = (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions"))
    stage(git_playground)
    assert apply_unit.main([str(git_playground), "02", "--check"]) == 0
    assert "chapter 02: passed" in capsys.readouterr().out
    assert (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions")) == heads
    assert course_md.read(git_playground).chapter("02").status == "outline"
    assert len(git(repo, "worktree", "list").splitlines()) == 1


def test_check_only_reports_a_failing_unit(git_playground):
    stage(git_playground, solved_text="// ข้อ 1: แรก\n// แนวทาง: x\nFAIL\n")
    assert apply_unit.main([str(git_playground), "02", "--check"]) == 1


def test_the_finish_unit_is_applied_without_changing_any_status(git_playground):
    stage(git_playground)
    apply_unit.apply(git_playground, "02")
    course_md.set_status(git_playground, "02", "done")
    for branch in ("main", "solutions"):
        (git_playground / "units" / "finish" / branch / "docs").mkdir(parents=True)
        (git_playground / "units" / "finish" / branch / "docs" / "cheatsheet.md").write_text("# cheatsheet\n", encoding="utf-8")
    assert apply_unit.apply(git_playground, "finish") == "committed"
    repo = git_playground / "playground"
    assert git(repo, "show", "solutions:docs/cheatsheet.md") == "# cheatsheet"
    assert git(repo, "log", "-1", "--format=%s", "main") == "docs: finish the course"
    assert [c.status for c in course_md.read(git_playground).chapters] == ["pilot", "done"]
    assert (git_playground / "units" / "02" / "main").is_dir()


def test_a_unit_whose_readme_drops_a_chapter_commits_nothing(git_playground):
    stage(git_playground)
    for branch in ("main", "solutions"):
        (git_playground / "units" / "02" / branch / "README.md").write_text("| 02 | `02-second` |\n", encoding="utf-8")
    with pytest.raises(apply_unit.ApplyError, match="01-first"):
        apply_unit.apply(git_playground, "02")


def test_no_solutions_branch_is_an_error_message_not_a_traceback(git_playground, capsys):
    git(git_playground / "playground", "branch", "-q", "-D", "solutions")
    stage(git_playground)
    assert apply_unit.main([str(git_playground), "02"]) == 1
    assert "solutions" in capsys.readouterr().err


def test_apply_says_the_users_uncommitted_changes_were_not_checked(git_playground, capsys):
    readme = git_playground / "playground" / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "my note\n", encoding="utf-8")
    stage(git_playground)
    assert apply_unit.main([str(git_playground), "02", "--check"]) == 0
    assert "uncommitted" in capsys.readouterr().out


def test_a_unit_that_changes_a_file_outside_its_folder_runs_every_built_chapter(git_playground, capsys):
    stage(git_playground)
    # The unit also brings chapter 01's file, as a worker's copy of a shared module would: chapter 01 now fails.
    broken = git_playground / "units" / "02" / "solutions" / "lessons" / "01-first"
    broken.mkdir(parents=True)
    (broken / "thing.test.ts").write_text("// ข้อ 1: แรก\n// แนวทาง: x\nFAIL\n", encoding="utf-8")
    assert apply_unit.main([str(git_playground), "02", "--check"]) == 1
    out = capsys.readouterr()
    assert "run-failed 01 solutions" in out.err and "lessons/01-first/thing.test.ts" in out.out


def test_a_unit_outside_its_folder_also_runs_run_all(git_playground):
    path = git_playground / "course.md"
    path.write_text(path.read_text(encoding="utf-8").replace("Run chapter:", "Run all: python3 -c \"raise SystemExit(4)\"\nRun chapter:"), encoding="utf-8")
    stage(git_playground)
    assert apply_unit.apply(git_playground, "02", commit=False) == "passed"
    for branch in ("main", "solutions"):
        (git_playground / "units" / "02" / branch / "shared.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(apply_unit.ApplyError, match="exited 4"):
        apply_unit.apply(git_playground, "02", commit=False)


def test_check_can_save_the_chapters_real_runs(git_playground):
    stage(git_playground)
    runs = git_playground / "runs"
    assert apply_unit.main([str(git_playground), "02", "--check", "--save-output", str(runs)]) == 0
    assert sorted(p.name for p in runs.iterdir()) == ["02-main.txt", "02-solutions.txt"]
    assert "lessons/02-second" in (runs / "02-solutions.txt").read_text(encoding="utf-8")


def test_a_commit_prints_each_branch_and_its_last_commit_for_the_report(git_playground, capsys):
    stage(git_playground)
    assert apply_unit.main([str(git_playground), "02"]) == 0
    out = capsys.readouterr().out
    repo = git_playground / "playground"
    for branch in ("main", "solutions"):
        sha = git(repo, "rev-parse", "--short", branch)
        assert f"{branch} {sha} " in out


def test_caches_a_run_left_in_the_unit_are_not_copied(git_playground):
    stage(git_playground)
    for branch in ("main", "solutions"):
        cache = git_playground / "units" / "02" / branch / "lessons" / "02-second" / "__pycache__"
        cache.mkdir()
        (cache / "thing.cpython-312.pyc").write_bytes("ข้อ 1: compiled".encode() + b"\x00\x01")
    assert apply_unit.apply(git_playground, "02") == "committed"
    assert "__pycache__" not in git(git_playground / "playground", "ls-tree", "-r", "--name-only", "main")


def test_a_hint_that_holds_the_answer_commits_nothing(git_playground):
    main = "// บทที่ 02\n// ข้อ 1: บอกโฟลเดอร์\n// แนวทาง: คำสั่งที่ใช้คือ pwd\n// 👉 เขียนตรงนี้\n"
    solved = "// บทที่ 02\n// ข้อ 1: บอกโฟลเดอร์\n// แนวทาง: คำสั่งที่ใช้คือ pwd\npwd\n"
    stage(git_playground, main_text=main, solved_text=solved)
    with pytest.raises(apply_unit.ApplyError, match="hint-gives-answer.*pwd"):
        apply_unit.apply(git_playground, "02")


def test_a_hint_that_names_only_a_direction_passes(git_playground):
    main = "// บทที่ 02\n// ข้อ 1: บอกโฟลเดอร์\n// แนวทาง: ดูคำสั่งที่พิมพ์ที่อยู่ปัจจุบันในตัวอย่าง\n// 👉 เขียนตรงนี้\n"
    solved = "// บทที่ 02\n// ข้อ 1: บอกโฟลเดอร์\n// แนวทาง: ดูคำสั่งที่พิมพ์ที่อยู่ปัจจุบันในตัวอย่าง\npwd\n}\n"
    stage(git_playground, main_text=main, solved_text=solved)
    assert apply_unit.apply(git_playground, "02") == "committed"


def test_the_skeleton_unit_updates_shared_files_on_both_branches_and_changes_no_status(git_playground):
    # After the pilot, code that several chapters' checks share moves into the skeleton once, before workers copy it into every chapter.
    repo = git_playground / "playground"
    for branch in ("main", "solutions"):
        (git_playground / "units" / "skeleton" / branch / "scripts").mkdir(parents=True)
        (git_playground / "units" / "skeleton" / branch / "scripts" / "shared.mjs").write_text("export const shared = 1;\n", encoding="utf-8")
    before = course_md.read(git_playground).chapter("01").status
    assert apply_unit.apply(git_playground, "skeleton") == "committed"
    assert show(repo, "main", "scripts/shared.mjs") == show(repo, "solutions", "scripts/shared.mjs") == "export const shared = 1;"
    assert course_md.read(git_playground).chapter("01").status == before
    assert git(repo, "log", "-1", "--format=%s", "main") == "chore: update the playground skeleton"


def test_a_skeleton_unit_that_breaks_a_built_chapter_commits_nothing(git_playground):
    repo = git_playground / "playground"
    heads = (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions"))
    for branch in ("main", "solutions"):
        (git_playground / "units" / "skeleton" / branch / "lessons" / "01-first").mkdir(parents=True)
        (git_playground / "units" / "skeleton" / branch / "lessons" / "01-first" / "thing.test.ts").write_text("// ข้อ 1: แรก\nFAIL\n", encoding="utf-8")
    with pytest.raises(apply_unit.ApplyError):
        apply_unit.apply(git_playground, "skeleton")
    assert (git(repo, "rev-parse", "main"), git(repo, "rev-parse", "solutions")) == heads


def test_a_check_named_after_the_chapter_folder_is_the_chapters_own_file(git_playground, capsys):
    # checks/02-second.check.mjs sits outside lessons/02-second/ but belongs to the chapter: no note, no full run.
    stage(git_playground)
    for branch in ("main", "solutions"):
        checks = git_playground / "units" / "02" / branch / "checks"
        checks.mkdir(parents=True)
        (checks / "02-second.check.mjs").write_text("// the chapter's own check\n", encoding="utf-8")
    notes = []
    assert apply_unit.apply(git_playground, "02", commit=False, notes=notes) == "passed"
    assert notes == []


def test_a_differently_named_file_outside_the_folder_still_runs_everything(git_playground):
    stage(git_playground)
    for branch in ("main", "solutions"):
        scripts = git_playground / "units" / "02" / branch / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "shared.mjs").write_text("// shared\n", encoding="utf-8")
    notes = []
    apply_unit.apply(git_playground, "02", commit=False, notes=notes)
    assert len(notes) == 1 and "scripts/shared.mjs" in notes[0]


def test_an_exercise_that_only_copies_the_worked_example_is_a_note_and_does_not_block(git_playground):
    example = "// ตัวอย่าง\nconst a = double(2);\nconst c = triple(1);\nshow(a);\n\n"
    main = example + "// ข้อ 1: ทำ\n// แนวทาง: ลอง\n// 👉 เขียนตรงนี้\n"
    stage(git_playground, main_text=main, solved_text=example + "// ข้อ 1: ทำ\n// แนวทาง: ลอง\nconst b = double(3);\nconst d = triple(2);\nshow(b);\n")
    notes = []
    assert apply_unit.apply(git_playground, "02", commit=False, notes=notes) == "passed"
    assert any("worked example" in note and note.startswith("note:") for note in notes)


def test_applying_a_concept_chapter_changes_nothing(git_playground):
    from conftest import COURSE_MD
    text = COURSE_MD.replace("| status |\n|---|---|---|---|---|---|---|", "| kind | status |\n|---|---|---|---|---|---|---|---|").replace(
        "| thing.ts | pilot |", "| thing.ts | practice | pilot |").replace("| other.ts | outline |", "| – | concept | building |")
    (git_playground / "course.md").write_text(text, encoding="utf-8")
    before = git(git_playground / "playground", "rev-parse", "main")
    result = apply_unit.apply(git_playground, "02", commit=True)
    assert result.startswith("concept")
    assert git(git_playground / "playground", "rev-parse", "main") == before


def test_files_in_both_are_copied_to_both_branches_once(git_playground):
    both = git_playground / "units" / "skeleton" / "both" / "scripts"
    both.mkdir(parents=True)
    (both / "shared.mjs").write_text("export const shared = 1;\n", encoding="utf-8")
    assert apply_unit.apply(git_playground, "skeleton") == "committed"
    repo = git_playground / "playground"
    for branch in ("main", "solutions"):
        assert show(repo, branch, "scripts/shared.mjs") == "export const shared = 1;"


def test_a_unit_with_only_a_both_folder_needs_no_main_or_solutions_folder(git_playground):
    both = git_playground / "units" / "skeleton" / "both"
    both.mkdir(parents=True)
    (both / "x.txt").write_text("x\n", encoding="utf-8")
    assert apply_unit.apply(git_playground, "skeleton") == "committed"
