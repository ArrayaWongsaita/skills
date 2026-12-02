from conftest import git, write_chapter

import check_playground as cp


def test_a_good_playground_is_ok(git_playground, capsys):
    assert cp.main([str(git_playground)]) == 0
    assert capsys.readouterr().out.strip() == "ok"


def test_a_failing_solution_is_run_failed_on_solutions(git_playground, capsys):
    repo = git_playground / "playground"
    git(repo, "checkout", "-q", "solutions")
    write_chapter(repo, "01-first", "// ข้อ 1: แรก\n// แนวทาง: x\nFAIL\n")
    git(repo, "commit", "-qam", "break")
    git(repo, "checkout", "-q", "main")
    assert cp.main([str(git_playground)]) == 1
    assert "run-failed 01 solutions" in capsys.readouterr().out


def test_no_solutions_branch_is_reported(git_playground):
    git(git_playground / "playground", "branch", "-q", "-D", "solutions")
    assert [f.kind for f in cp.check(git_playground)] == ["no-solutions-branch"]


def test_the_users_checkout_is_never_switched(git_playground):
    repo = git_playground / "playground"
    head = git(repo, "rev-parse", "HEAD")
    cp.check(git_playground)  # it reads main and then solutions: a check that switched the checkout would end on solutions
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert git(repo, "rev-parse", "HEAD") == head
    assert len(git(repo, "worktree", "list").splitlines()) == 1


def test_uncommitted_changes_are_left_alone_and_named(git_playground, capsys):
    readme = git_playground / "playground" / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "my note\n", encoding="utf-8")
    assert cp.main([str(git_playground)]) == 0
    assert "uncommitted" in capsys.readouterr().out
    assert readme.read_text(encoding="utf-8").endswith("my note\n")


def test_save_output_writes_each_branch_run(git_playground, tmp_path):
    out = tmp_path / "runs"
    cp.check(git_playground, save_output=out)
    assert "ran lessons/01-first" in (out / "01-main.txt").read_text(encoding="utf-8")
    assert (out / "01-solutions.txt").is_file()


def test_no_run_checks_structure_only(git_playground):
    repo = git_playground / "playground"
    (repo / "check_setup.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
    git(repo, "commit", "-qam", "break setup")
    assert cp.check(git_playground, run_commands=False) == []
    assert [f.kind for f in cp.check(git_playground)] == ["run-failed"]


def test_a_chapter_flag_checks_only_that_chapter(git_playground, capsys):
    assert cp.main([str(git_playground), "--chapter", "01", "--no-run"]) == 0


def test_each_run_gets_a_free_port_of_its_own(tmp_path):
    code1, out1 = cp.run('python3 -c "import os; print(os.environ[\'PLAYGROUND_PORT\'])"', tmp_path)
    code2, out2 = cp.run('echo ${PLAYGROUND_PORT}', tmp_path)
    assert code1 == code2 == 0
    assert int(out1) > 1024 and int(out2) > 1024


def test_saved_output_does_not_show_the_temporary_worktree(git_playground, tmp_path):
    repo = git_playground / "playground"
    (repo / "run_chapter.py").write_text("import os, sys\nprint('in', os.getcwd(), os.path.realpath(os.getcwd()))\n", encoding="utf-8")
    git(repo, "commit", "-qam", "print cwd")
    git(repo, "checkout", "-q", "solutions")
    git(repo, "checkout", "-q", "main", "--", "run_chapter.py")
    git(repo, "commit", "-qam", "print cwd")
    git(repo, "checkout", "-q", "main")
    out = tmp_path / "runs"
    cp.check(git_playground, save_output=out)
    text = (out / "01-main.txt").read_text(encoding="utf-8")
    assert "playground-" not in text and text.startswith("in ~/playground ~/playground")


def test_a_timed_out_command_leaves_no_process_behind(tmp_path):
    import os
    import time

    code, _ = cp.run("python3 -c \"import os, time; open('pid', 'w').write(str(os.getpid())); time.sleep(30)\"; true", tmp_path, timeout=2)
    assert code == 124
    pid = int((tmp_path / "pid").read_text())
    time.sleep(0.5)
    try:
        os.kill(pid, 0)
        alive = True
    except ProcessLookupError:
        alive = False
    assert not alive


def test_run_all_runs_on_both_branches_in_a_whole_check(git_playground):
    course_md_path = git_playground / "course.md"
    text = course_md_path.read_text(encoding="utf-8")
    course_md_path.write_text(text.replace("Run chapter:", "Run all: python3 -c \"raise SystemExit(4)\"\nRun chapter:"), encoding="utf-8")
    found = cp.check(git_playground)
    assert sorted((f.kind, f.branch) for f in found) == [("run-failed", "main"), ("run-failed", "solutions")]
    assert all("exited 4" in f.detail for f in found)
    assert cp.check(git_playground, chapter="01") == []


def test_a_failed_chapter_run_shows_enough_of_its_output_to_see_every_exercise(git_playground):
    import check_playground as cp2
    long = "\n".join(f"line {n}" for n in range(1, 61))
    detail = cp2._tail(long)
    assert "line 1\n" in detail and "line 60" in detail
    longer = "\n".join(f"line {n}" for n in range(1, 201))
    cut = cp2._tail(longer)
    assert "line 200" in cut and "line 1\n" not in cut and "--save-output" in cut


def test_a_run_shows_the_worktree_as_an_absolute_stand_in_so_a_path_keeps_its_kind(tmp_path):
    # pwd prints an absolute path; shown as "./lessons" it would contradict a slide on absolute paths.
    tree = tmp_path / "wt"
    tree.mkdir()
    out = cp._clean(f"{tree}/lessons/01\nrootdir: {tree}\n", tree)
    assert out == "~/playground/lessons/01\nrootdir: ~/playground\n"


def _concept(course_dir, status="review"):
    from conftest import COURSE_MD
    text = COURSE_MD.replace("| status |\n|---|---|---|---|---|---|---|", "| kind | status |\n|---|---|---|---|---|---|---|---|").replace(
        "| thing.ts | pilot |", "| thing.ts | practice | pilot |").replace("| other.ts | outline |", f"| – | concept | {status} |")
    (course_dir / "course.md").write_text(text, encoding="utf-8")


def test_whole_check_does_not_look_for_a_concept_chapters_folder(git_playground):
    _concept(git_playground)
    assert cp.check(git_playground, run_commands=False) == []


def test_readme_must_still_name_a_built_concept_chapter(git_playground):
    _concept(git_playground)
    readme = git_playground / "playground" / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("| 02 | `02-second` |\n", ""), encoding="utf-8")
    git(git_playground / "playground", "commit", "-qam", "readme")
    git(git_playground / "playground", "checkout", "-q", "solutions")
    git(git_playground / "playground", "checkout", "main", "--", "README.md")
    git(git_playground / "playground", "commit", "-qam", "readme")
    git(git_playground / "playground", "checkout", "-q", "main")
    assert any(f.kind == "readme" and "02-second" in f.detail for f in cp.check(git_playground, run_commands=False))


def test_a_one_chapter_check_of_a_concept_chapter_says_it_was_skipped_and_still_passes(git_playground):
    _concept(git_playground)
    found = cp.check(git_playground, chapter="02", run_commands=False)
    assert [f.kind for f in found] == ["concept-skipped"] and "slides only" in found[0].detail
    assert "concept-skipped" in cp.NOTES


def test_a_course_of_only_concept_chapters_checks_ok(git_playground):
    _concept(git_playground)
    text = (git_playground / "course.md").read_text(encoding="utf-8").replace("| practice | pilot |", "| concept | review |")
    (git_playground / "course.md").write_text(text, encoding="utf-8")
    assert cp.check(git_playground, run_commands=False) == []


def test_whole_check_skips_a_pilot_chapter_with_no_folder(git_playground):
    text = (git_playground / "course.md").read_text(encoding="utf-8").replace("| other.ts | outline |", "| other.ts | pilot |")
    (git_playground / "course.md").write_text(text, encoding="utf-8")
    assert [f for f in cp.check(git_playground, run_commands=False) if f.kind == "missing-folder"] == []


def test_a_main_run_that_names_no_exercise_is_a_finding(git_playground):
    repo = git_playground / "playground"
    (repo / "run_chapter.py").write_text("print('no file to edit')\n", encoding="utf-8")
    git(repo, "commit", "-qam", "runner that names nothing")
    found = [f for f in cp.check(git_playground) if f.kind == "run-names-no-exercise"]
    assert [(f.chapter, f.branch) for f in found] == [("01", "main")]


def test_a_main_run_that_names_an_exercise_is_not_a_finding(git_playground):
    assert [f for f in cp.check(git_playground) if f.kind == "run-names-no-exercise"] == []


def _runner(git_playground, text):
    repo = git_playground / "playground"
    (repo / "run_chapter.py").write_text(f"print({text!r})\n", encoding="utf-8")
    git(repo, "commit", "-qam", "runner")


def test_an_exercise_number_followed_directly_by_thai_text_is_named(git_playground):
    _runner(git_playground, "ข้อ 1ยังไม่เสร็จ")
    assert [f for f in cp.check(git_playground) if f.kind == "run-names-no-exercise"] == []


def test_an_exercise_number_written_with_a_leading_zero_is_named(git_playground):
    _runner(git_playground, "ข้อ 01: ยังไม่เสร็จ")
    assert [f for f in cp.check(git_playground) if f.kind == "run-names-no-exercise"] == []


def test_run_all_is_not_run_until_a_chapter_folder_exists(git_playground):
    repo = git_playground / "playground"
    for branch in ("main", "solutions"):
        git(repo, "checkout", "-q", branch)
        git(repo, "rm", "-rq", "lessons")
        git(repo, "commit", "-qm", f"no chapter on {branch}")
    git(repo, "checkout", "-q", "main")
    course_md_path = git_playground / "course.md"
    text = course_md_path.read_text(encoding="utf-8")
    text = text.replace("Run chapter:", "Run all: python3 -c \"raise SystemExit(5)\"\nRun chapter:").replace("| pilot |", "| outline |").replace("| review |", "| outline |")
    course_md_path.write_text(text, encoding="utf-8")
    assert [f for f in cp.check(git_playground) if f.kind == "run-failed"] == []
