from pathlib import Path

import check_playground as cp
import course_md

EXERCISE = """// ================================================
// บทที่ 01: เรื่องแรก
// ฝึก: something
// ตัวอย่าง:
//   example();
// ================================================

// ข้อ 1: แรก
// แนวทาง: ลองแบบนี้
test.todo("one");
// 👉 เขียน test ของข้อ 1 ตรงนี้

// ข้อ 2: สอง
// แนวทาง: ลองแบบนั้น
test.todo("two");
// 👉 เขียน test ของข้อ 2 ตรงนี้

// ข้อ 3: สาม
// แนวทาง: ลองอีกแบบ
test.todo("three");
// 👉 เขียน test ของข้อ 3 ตรงนี้
"""
SOLVED = EXERCISE.replace('test.todo("one");\n// 👉 เขียน test ของข้อ 1 ตรงนี้', 'test("one", () => {});').replace(
    'test.todo("two");\n// 👉 เขียน test ของข้อ 2 ตรงนี้', 'test("two", () => {});').replace(
    'test.todo("three");\n// 👉 เขียน test ของข้อ 3 ตรงนี้', 'test("three", () => {});')


def course(*rows: tuple[str, str, str]) -> course_md.Course:
    chapters = [course_md.Chapter(nn, slug, "t", "p", "–", "x", status) for nn, slug, status in rows]
    return course_md.Course(chapters_dir="lessons", commands={"install": "true", "setup": "true", "chapter": "true"}, chapters=chapters)


def make_tree(root: Path, chapters: dict[str, str], readme: str) -> Path:
    for folder, text in chapters.items():
        (root / "lessons" / folder).mkdir(parents=True)
        (root / "lessons" / folder / "thing.test.ts").write_text(text, encoding="utf-8", newline="")
    (root / "README.md").write_text(readme, encoding="utf-8")
    return root


def test_a_well_formed_main_tree_has_no_findings(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "| 01 | `01-first` |")
    assert cp.check_tree(root, course(("01", "first", "pilot")), "main") == []


def test_a_well_formed_solutions_tree_has_no_findings(tmp_path):
    root = make_tree(tmp_path, {"01-first": SOLVED}, "| 01 | `01-first` |")
    assert cp.check_tree(root, course(("01", "first", "pilot")), "solutions") == []


def test_a_missing_marker_is_an_exercise_shape_finding(tmp_path):
    broken = EXERCISE.replace("// 👉 เขียน test ของข้อ 3 ตรงนี้\n", "")
    root = make_tree(tmp_path, {"01-first": broken}, "01-first")
    [finding] = cp.check_tree(root, course(("01", "first", "pilot")), "main")
    assert (finding.kind, finding.chapter, finding.branch) == ("exercise-shape", "01", "main")
    assert "3 exercises, 3 hints, 2 markers" in finding.detail


def test_a_marker_left_on_solutions_is_named(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    [finding] = cp.check_tree(root, course(("01", "first", "pilot")), "solutions")
    assert (finding.kind, finding.chapter, finding.branch) == ("leftover-marker", "01", "solutions")


def test_unbuilt_chapters_are_not_checked(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    assert cp.check_tree(root, course(("01", "first", "pilot"), ("02", "second", "outline")), "main") == []


def test_a_missing_folder_and_a_missing_exercise_are_named(tmp_path):
    root = make_tree(tmp_path, {"01-first": "no exercises here\n"}, "01-first 02-second")
    kinds = sorted((f.kind, f.chapter) for f in cp.check_tree(root, course(("01", "first", "pilot"), ("02", "second", "review")), "main"))
    assert kinds == [("missing-folder", "02"), ("no-exercise", "01")]


def test_the_readme_must_name_every_built_chapter(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE, "02-second": EXERCISE}, "only 01-first here")
    [finding] = cp.check_tree(root, course(("01", "first", "done"), ("02", "second", "review")), "main")
    assert finding.kind == "readme" and "02-second" in finding.detail


def test_crlf_exercise_file_is_read_like_lf(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE.replace("\n", "\r\n")}, "01-first")
    assert cp.check_tree(root, course(("01", "first", "pilot")), "main") == []
    assert cp.exercise_shape(EXERCISE.replace("\n", "\r\n")) == (3, 3, 3)


def test_only_checks_one_chapter(tmp_path):
    root = make_tree(tmp_path, {"01-first": "broken\n", "02-second": EXERCISE}, "01-first 02-second")
    assert cp.check_tree(root, course(("01", "first", "done"), ("02", "second", "building")), "main", only="02") == []


def test_a_finding_prints_as_one_line():
    assert cp.Finding("run-failed", "01", "main", "exit 1").line() == "run-failed 01 main: exit 1"
    assert cp.Finding("readme", None, "main", "x").line() == "readme - main: x"


def test_solutions_copies_in_a_dot_folder_are_not_the_exercise_file(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    (root / "lessons" / "01-first" / ".solutions").mkdir()
    (root / "lessons" / "01-first" / ".solutions" / "a.test.ts").write_text(SOLVED, encoding="utf-8")
    assert cp.check_tree(root, course(("01", "first", "pilot")), "main") == []


def test_a_given_test_that_names_its_exercises_is_not_the_exercise_file(tmp_path):
    # The learner writes the code; the given tests are named after the exercises and sort before the exercise file.
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "| 01 | `01-first` |")
    folder = root / "lessons" / "01-first"
    (folder / "thing.test.ts").rename(folder / "thing.ts")
    (folder / "app.test.ts").write_text('test("ข้อ 1: one", () => {});\ntest("ข้อ 2: two", () => {});\n', encoding="utf-8")
    assert cp.exercise_file(folder).name == "thing.ts"
    two = course(("01", "first", "pilot"))
    two.chapters[0] = course_md.Chapter("01", "first", "t", "p", "–", "x", "pilot", files=2, files_reason="the exercise file and its given checks")
    assert cp.check_tree(root, two, "main") == []


def test_a_building_chapter_not_applied_yet_is_not_a_missing_folder(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first 02-second")
    assert cp.check_tree(root, course(("01", "first", "done"), ("02", "second", "building")), "main") == []
    [finding] = cp.check_tree(root, course(("01", "first", "done"), ("02", "second", "review")), "main")
    assert finding.kind == "missing-folder"


def test_the_readme_check_matches_whole_folder_names(tmp_path):
    root = make_tree(tmp_path, {"01-intro": EXERCISE}, "| 101-intro |")
    [finding] = cp.check_tree(root, course(("01", "intro", "pilot")), "main")
    assert finding.kind == "readme" and "01-intro" in finding.detail


def test_one_chapter_check_still_needs_every_built_chapter_in_the_readme(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE, "02-second": EXERCISE}, "only 02-second")
    [finding] = cp.check_tree(root, course(("01", "first", "done"), ("02", "second", "building")), "main", only="02")
    assert finding.kind == "readme" and "01-first" in finding.detail


def test_the_readme_must_name_the_setup_check_and_the_solutions_branch(tmp_path):
    c = course(("01", "first", "pilot"))
    c.commands["setup"] = "pnpm test setup-check"
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    kinds = [f.detail for f in cp.check_tree(root, c, "main", readme_sections=True)]
    assert any("pnpm test setup-check" in d for d in kinds) and any("solutions" in d for d in kinds)


def _readme_details(tmp_path, readme):
    c = course(("01", "first", "pilot"))
    root = make_tree(tmp_path, {"01-first": EXERCISE}, f"`true` first. 01-first\n{readme}\n")
    return [f.detail for f in cp.check_tree(root, c, "main", readme_sections=True)]


def test_the_readme_may_not_switch_to_solutions_without_a_stash(tmp_path):
    [detail] = _readme_details(tmp_path, "Answers: `git switch solutions`")
    assert "git switch solutions" in detail and "stash" in detail


def test_the_readme_may_not_read_a_local_solutions_branch_a_clone_does_not_have(tmp_path):
    details = _readme_details(tmp_path, "`git show solutions:lessons/01-first/thing.test.ts`\n`git diff main solutions -- lessons/01-first`")
    assert len(details) == 2 and all("origin/solutions" in d for d in details)


def test_the_readme_forms_that_work_in_a_learners_clone_pass(tmp_path):
    readme = ("`git show origin/solutions:lessons/01-first/thing.test.ts`\n"
              "`git diff main origin/solutions -- lessons/01-first`\n"
              "`git stash` then `git switch solutions`, and `git switch main` then `git stash pop`")
    assert _readme_details(tmp_path, readme) == []


def test_files_the_learner_does_not_edit_are_not_counted(tmp_path):
    # A server the chapter gives, a page that shows the result and the checks sit beside the one file the learner edits.
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    folder = root / "lessons" / "01-first"
    for given in ("server.ts", "page.tsx", "check.test.ts"):
        (folder / given).write_text("export const given = 1;\n", encoding="utf-8")
    assert cp.check_tree(root, course(("01", "first", "pilot")), "main") == []


def test_a_second_file_the_learner_edits_is_a_finding_that_names_it(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    (root / "lessons" / "01-first" / "client.ts").write_text("// 👉 เขียนตรงนี้\n", encoding="utf-8")
    [finding] = cp.check_tree(root, course(("01", "first", "pilot")), "main")
    assert finding.kind == "too-many-files" and finding.chapter == "01"
    assert "client.ts" in finding.detail and "thing.test.ts" in finding.detail and "edit" in finding.detail
    assert "another chapter" in finding.detail or "split" in finding.detail


def test_a_row_that_declares_two_edited_files_allows_two(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    (root / "lessons" / "01-first" / "client.ts").write_text("// 👉 เขียนตรงนี้\n", encoding="utf-8")
    two = course(("01", "first", "pilot"))
    two.chapters[0] = course_md.Chapter("01", "first", "t", "p", "–", "x", "pilot", files=2, files_reason="the server and the client cannot be tried apart")
    assert cp.check_tree(root, two, "main") == []
    (root / "lessons" / "01-first" / "third.ts").write_text("// 👉 เขียนตรงนี้\n", encoding="utf-8")
    assert [f.kind for f in cp.check_tree(root, two, "main")] == ["too-many-files"]


def test_hidden_files_and_dot_folders_do_not_count_as_files(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "01-first")
    folder = root / "lessons" / "01-first"
    (folder / ".solutions").mkdir()
    (folder / ".solutions" / "thing.test.ts").write_text(SOLVED, encoding="utf-8")
    (folder / ".gitkeep").write_text("", encoding="utf-8")
    assert cp.check_tree(root, course(("01", "first", "pilot")), "main") == []


# ---- the exercise that only copies the worked example --------------------------------------------------------

EXAMPLE_MAIN = """// บทที่ 01
// ตัวอย่าง: res.end(JSON.stringify({ pong: true }));
export const pong = make((req, res) => {
  res.setHeader('Content-Type', 'application/json');
  res.end(JSON.stringify({ pong: true }));
});

// ข้อ 1: ให้ตอบ { ok: true, n: 2 } เป็น JSON
// แนวทาง: ลองดู
// 👉 เขียนตรงนี้
"""


def solved(answer: str) -> str:
    return EXAMPLE_MAIN.replace("// 👉 เขียนตรงนี้\n", answer)


def test_an_answer_with_the_same_shape_as_the_worked_example_is_reported():
    text = cp.copies_example(EXAMPLE_MAIN, solved("export const server = make((req, res) => {\n  res.setHeader('Content-Type', 'application/json');\n  res.end(JSON.stringify({ ok: true, n: 2 }));\n});\n"))
    assert text is not None and "worked example" in text and "ข้อ 1" in text


def test_an_answer_that_uses_something_the_example_does_not_is_not_reported():
    answer = "export const server = make((req, res) => {\n  const body = JSON.parse(readBody(req));\n  res.end(JSON.stringify(body));\n});\n"
    assert cp.copies_example(EXAMPLE_MAIN, solved(answer)) is None


def test_an_exercise_with_no_code_in_its_answer_is_not_reported():
    assert cp.copies_example(EXAMPLE_MAIN, solved("// nothing to add\n")) is None


def test_a_comment_in_the_header_that_holds_the_answers_call_counts_as_the_example():
    main = "// make(a);\n// res.end(JSON.stringify(x));\n// log(1);\n\n// ข้อ 1: ทำ\n// แนวทาง: ลอง\n// 👉 เขียนตรงนี้\n"
    answer = main.replace("// 👉 เขียนตรงนี้\n", "make(b);\nres.end(JSON.stringify(y));\nlog(2);\n")
    assert cp.copies_example(main, answer) is not None


def test_a_one_line_answer_is_never_reported_as_a_copy():
    main = "// const a = 1;\n\n// ข้อ 1: ทำ\n// แนวทาง: ลอง\n// 👉 เขียนตรงนี้\n"
    assert cp.copies_example(main, main.replace("// 👉 เขียนตรงนี้\n", "const b = 2;\n")) is None


# ---- the README says how to tell which file to edit ----------------------------------------------------------

def test_a_chapter_with_given_files_needs_a_readme_that_explains_the_marker(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "`true` first. 01-first answers on `solutions`\n")
    (root / "lessons" / "01-first" / "server.ts").write_text("export const given = 1;\n", encoding="utf-8")
    details = [f.detail for f in cp.check_tree(root, course(("01", "first", "pilot")), "main", readme_sections=True)]
    assert any("👉" in d and "which file" in d for d in details)


def test_the_readme_that_explains_the_marker_passes(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "`true` first. 01-first answers on `solutions`\nThe file to edit is the one with a 👉 line; the others are given.\n")
    (root / "lessons" / "01-first" / "server.ts").write_text("export const given = 1;\n", encoding="utf-8")
    details = [f.detail for f in cp.check_tree(root, course(("01", "first", "pilot")), "main", readme_sections=True)]
    assert not any("which file" in d for d in details)


def test_a_course_of_single_file_chapters_needs_no_such_sentence(tmp_path):
    root = make_tree(tmp_path, {"01-first": EXERCISE}, "`true` first. 01-first answers on `solutions`\n")
    details = [f.detail for f in cp.check_tree(root, course(("01", "first", "pilot")), "main", readme_sections=True)]
    assert not any("which file" in d for d in details)
