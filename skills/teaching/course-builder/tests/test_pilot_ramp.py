import pilot_ramp

COURSE = """# A made-up course

Learner: new
Goal: g
Pilot: 01–03

## Playground

Chapters folder: lessons
Install: true
Setup check: true
Run chapter: true {folder}

## Outline

| NN | slug | title | practises | builds on | under test | status |
|---|---|---|---|---|---|---|
| 01 | one | One | a | – | x | done |
| 02 | two | Two | a, b | 01 | y | done |
| 03 | three | Three | a, b, c, d, e | 01, 02 | z | pilot |
| 04 | four | Four | a | 03 | w | outline |
"""


def exercise_file(n_exercises, extra_lines=0):
    body = "".join(f"// ข้อ {i}: x\n// แนวทาง: h\n// 👉 เขียนตรงนี้\n" for i in range(1, n_exercises + 1))
    return "// header\n" * (3 + extra_lines) + body


def build(tmp_path, chapters):
    """chapters: {nn: (exercises, extra header lines, slides, extra files)}"""
    (tmp_path / "course.md").write_text(COURSE, encoding="utf-8")
    for nn, (exercises, extra, slides, more_files) in chapters.items():
        slug = {"01": "one", "02": "two", "03": "three"}[nn]
        folder = tmp_path / "units" / nn / "main" / "lessons" / f"{nn}-{slug}"
        folder.mkdir(parents=True)
        (folder / f"{nn}-{slug}.js").write_text(exercise_file(exercises, extra), encoding="utf-8")
        for i in range(more_files):
            (folder / f"extra{i}.js").write_text("// 👉 edited\n", encoding="utf-8")
        part = tmp_path / "web" / "src" / "parts"
        part.mkdir(parents=True, exist_ok=True)
        (part / f"part-{nn}.tsx").write_text("".join(f'<Explain id="{int(nn)}-{i:03d}" />\n' for i in range(1, slides + 1)), encoding="utf-8")


def test_the_table_has_one_row_per_pilot_chapter_with_counts_read_from_the_files(tmp_path):
    build(tmp_path, {"01": (3, 0, 12, 0), "02": (3, 2, 14, 0), "03": (3, 4, 15, 1)})
    rows = pilot_ramp.ramp(tmp_path)
    assert [r["nn"] for r in rows] == ["01", "02", "03"]
    assert [r["ideas"] for r in rows] == [1, 2, 5]
    assert [r["exercises"] for r in rows] == [3, 3, 3]
    assert [r["files"] for r in rows] == [1, 1, 2]
    assert [r["given"] for r in rows] == [0, 0, 0]
    assert [r["slides"] for r in rows] == [12, 14, 15]
    assert rows[1]["lines"] > rows[0]["lines"]


def test_a_column_that_jumps_is_marked_and_named(tmp_path):
    build(tmp_path, {"01": (3, 0, 12, 0), "02": (3, 0, 13, 0), "03": (6, 0, 13, 0)})
    text = pilot_ramp.report(tmp_path)
    assert "| 03 |" in text and "▲" in text
    assert "chapter 03" in text and "exercises" in text and "jumps" in text


def test_a_steady_ramp_has_no_jump(tmp_path):
    build(tmp_path, {"01": (3, 0, 12, 0), "02": (3, 0, 13, 0), "03": (3, 0, 14, 0)})
    course = tmp_path / "course.md"
    course.write_text(course.read_text(encoding="utf-8").replace("a, b, c, d, e", "a, b, c"), encoding="utf-8")
    assert "▲" not in pilot_ramp.report(tmp_path)


def test_a_chapter_not_built_yet_is_left_out_with_a_note(tmp_path):
    build(tmp_path, {"01": (3, 0, 12, 0)})
    text = pilot_ramp.report(tmp_path)
    assert "| 01 |" in text and "| 02 |" not in text and "not built" in text


def test_given_files_are_counted_apart_from_the_files_the_learner_edits(tmp_path):
    build(tmp_path, {"01": (1, 0, 12, 0)})
    folder = tmp_path / "units" / "01" / "main" / "lessons" / "01-one"
    (folder / "server.js").write_text("export const given = 1;\n", encoding="utf-8")
    (folder / "check.test.js").write_text("export const given = 2;\n", encoding="utf-8")
    [row] = pilot_ramp.ramp(tmp_path)
    assert (row["files"], row["given"]) == (1, 2)
    assert row["lines"] == len(exercise_file(1).splitlines())


# ---- check code the pilot chapters copy from each other --------------------------------------------------

HELPER = "".join(f"function readAnswer{i}(source) {{ return source.slice(source.indexOf('👉') + {i}); }}\n" for i in range(10))


def with_checks(tmp_path, first, second):
    build(tmp_path, {"01": (1, 0, 12, 0), "02": (1, 0, 12, 0)})
    for nn, text in (("01", first), ("02", second)):
        folder = tmp_path / "units" / nn / "main" / "checks"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{nn}.check.mjs").write_text(text, encoding="utf-8")


def test_check_files_that_hold_the_same_helper_lines_are_named(tmp_path):
    with_checks(tmp_path, HELPER + "check('one');\n", HELPER + "check('two');\n")
    shared = pilot_ramp.shared_check_lines(tmp_path)
    assert shared and shared[0][0] >= 10
    assert "move them to the skeleton" in pilot_ramp.report(tmp_path)


def test_checks_that_only_share_a_few_lines_are_left_alone(tmp_path):
    with_checks(tmp_path, "import { x } from './helper.mjs';\ncheck('one');\n", "import { x } from './helper.mjs';\ncheck('two');\n")
    assert pilot_ramp.shared_check_lines(tmp_path) == []
    assert "skeleton" not in pilot_ramp.report(tmp_path)


def test_a_concept_chapter_is_left_out_of_the_ramp_and_named(tmp_path):
    build(tmp_path, {"01": (3, 0, 12, 0), "03": (3, 0, 14, 0)})
    course = tmp_path / "course.md"
    text = course.read_text(encoding="utf-8").replace("| status |\n|---|---|---|---|---|---|---|", "| kind | status |\n|---|---|---|---|---|---|---|---|")
    for old in ("| x | done |", "| y | done |", "| z | pilot |", "| w | outline |"):
        text = text.replace(old, old.replace("| done |", "| practice | done |").replace("| pilot |", "| practice | pilot |").replace("| outline |", "| practice | outline |"))
    text = text.replace("| y | practice | done |", "| – | concept | done |")
    course.write_text(text, encoding="utf-8")
    assert [r["nn"] for r in pilot_ramp.ramp(tmp_path)] == ["01", "03"]
    report = pilot_ramp.report(tmp_path)
    assert "concept chapters skipped: 02" in report and "not built yet: 02" not in report


def test_a_course_of_only_concept_chapters_has_an_empty_ramp(tmp_path):
    (tmp_path / "course.md").write_text(COURSE.replace("| status |\n|---|---|---|---|---|---|---|", "| kind | status |\n|---|---|---|---|---|---|---|---|").replace("| done |", "| concept | done |").replace("| pilot |", "| concept | pilot |").replace("| outline |", "| concept | outline |"), encoding="utf-8")
    assert pilot_ramp.ramp(tmp_path) == []
    assert "concept chapters skipped: 01, 02, 03" in pilot_ramp.report(tmp_path)


def test_ideas_are_counted_by_separators_and_joining_words_not_by_spaces():
    assert pilot_ramp.count_ideas("ตัดข้อความ แล้วนับชิ้น") == 1  # one sequential action; ideas are separated by a comma or ·
    assert pilot_ramp.count_ideas("ตัดข้อความ, นับชิ้น") == 2
    assert pilot_ramp.count_ideas("a, b · c; d") == 4
    assert pilot_ramp.count_ideas("read and write") == 2
    assert pilot_ramp.count_ideas("one two three") == 1
    assert pilot_ramp.count_ideas("") == 0


def test_a_long_practises_cell_with_no_separator_gets_a_note(tmp_path):
    text = COURSE.replace("| a, b | 01 |", "| อ่านตาราง หาค่าของชิ้น เทียบกับตัวอย่าง ตอบเป็นข้อความ แล้วเขียนผล | 01 |")
    (tmp_path / "course.md").write_text(text, encoding="utf-8")
    out = pilot_ramp.report(tmp_path)
    assert "chapter 02: `practises` is 5 words with no separator" in out and "comma" in out


def test_a_short_or_separated_practises_cell_gets_no_note(tmp_path):
    (tmp_path / "course.md").write_text(COURSE, encoding="utf-8")
    assert "no separator" not in pilot_ramp.report(tmp_path)
