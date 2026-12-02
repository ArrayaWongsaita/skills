import re

from conftest import SKILL_DIR


def _texts():
    return {p.relative_to(SKILL_DIR).as_posix(): p.read_text(encoding="utf-8") for p in [SKILL_DIR / "SKILL.md", *sorted((SKILL_DIR / "references").glob("*.md"))]}


def test_frontmatter_names_the_folder():
    head = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert re.search(r"^name: course-builder$", head, re.M)
    assert re.search(r"^description: Use when ", head, re.M)


def test_every_script_the_skill_names_exists():
    named = {name for text in _texts().values() for name in re.findall(r"<skill>/scripts/([\w-]+\.py)", text)}
    assert {"course_md.py", "check_playground.py", "init_playground.py", "apply_unit.py"} <= named
    assert [n for n in sorted(named) if not (SKILL_DIR / "scripts" / n).is_file()] == []


def test_every_flag_shown_is_one_the_script_takes():
    for rel, text in _texts().items():
        for line in text.splitlines():
            for script in re.findall(r"<skill>/scripts/([\w-]+\.py)", line):
                source = (SKILL_DIR / "scripts" / script).read_text(encoding="utf-8")
                for flag in re.findall(r"(?<![-\w])(--[a-z][a-z-]*)", line):
                    assert f'"{flag}"' in source, f"{rel}: {flag} is not an option of {script}"


def test_every_reference_starts_with_a_heading_and_says_who_reads_it():
    for path in sorted((SKILL_DIR / "references").glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("# "), path.name
        assert lines[2].startswith("Read this"), f"{path.name}: line 3 must say when to read it"


def test_skill_md_points_at_every_reference():
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert [p.name for p in sorted((SKILL_DIR / "references").glob("*.md")) if f"references/{p.name}" not in skill] == []


def test_the_skill_never_pushes():
    texts = _texts()
    assert "never push" in texts["SKILL.md"].lower()
    assert [rel for rel, text in texts.items() if "git push" in text] == []


def test_the_worker_brief_names_the_course_files_and_asks_for_skill_problems():
    waves = (SKILL_DIR / "references" / "waves.md").read_text(encoding="utf-8")
    brief = waves.split("```")[1]
    for needle in ("course.md", "pattern.md", "units/", "--check", "Skill problem:"):
        assert needle in brief, needle


def test_the_outline_reference_shows_the_format_the_parser_reads(tmp_path):
    import course_md

    outline = (SKILL_DIR / "references" / "outline.md").read_text(encoding="utf-8")
    example = re.search(r"```markdown\n(.*?)```", outline, re.S).group(1)
    course = course_md.parse(example)
    assert course.chapters and set(course.commands) == {"install", "setup", "chapter", "all"}


def test_the_worker_brief_keeps_the_worker_away_from_sync_and_the_finish_has_its_own_unit():
    waves = (SKILL_DIR / "references" / "waves.md").read_text(encoding="utf-8")
    brief = waves.split("```")[1]
    assert "--unit <NN>" in brief and "runs/<NN>-solutions.txt" in brief and "check-dist" in brief and "--port <port>" in brief
    assert "exec tsc --noEmit" in brief  # vite build alone does not type-check the slides
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "apply_unit.py <course_dir> finish" in skill and "units/finish/" in skill
    assert "PLAYGROUND_PORT" in (SKILL_DIR / "references" / "playground.md").read_text(encoding="utf-8")


def test_the_worker_brief_approves_the_plan_by_pattern_and_saves_real_runs():
    brief = (SKILL_DIR / "references" / "waves.md").read_text(encoding="utf-8").split("```")[1]
    assert "Status: approved (pattern.md)" in brief
    assert "--check --save-output <course_dir>/runs" in brief


def test_the_playground_brief_names_both_kinds_of_exercise_and_readable_failures():
    playground = (SKILL_DIR / "references" / "playground.md").read_text(encoding="utf-8")
    for needle in ("The learner writes the test.", "The learner writes the code, and the checks are given.",
                   "A wrong answer's output must be readable", "never the code to write", "origin/solutions"):
        assert needle in playground, needle
    pilot = (SKILL_DIR / "references" / "pilot-and-pattern.md").read_text(encoding="utf-8")
    assert "No slide shows an exercise's answer" in pilot and "The Closing leads on and does not teach the playground" in pilot


def test_the_outline_says_a_chapter_is_one_file_before_the_user_approves():
    outline = (SKILL_DIR / "references" / "outline.md").read_text(encoding="utf-8")
    proposing = outline.split("## Proposing the outline")[1]
    assert "**one file the learner edits**" in proposing and "a file per exercise" in proposing


def test_a_stand_in_names_what_the_folder_is_not_always_the_playground():
    text = (SKILL_DIR / "references" / "playground.md").read_text(encoding="utf-8")
    assert "Never show a folder that is not the playground as `~/playground`" in text


def test_commands_typed_into_a_script_are_the_code_kind_of_exercise():
    text = (SKILL_DIR / "references" / "playground.md").read_text(encoding="utf-8")
    assert "the commands of a command-line tool" in text


def test_a_wave_worker_stops_only_its_own_listening_server():
    brief = (SKILL_DIR / "references" / "waves.md").read_text(encoding="utf-8").split("```")[1]
    assert "lsof -ti tcp:<port> -sTCP:LISTEN" in brief


def _ref(name):
    return (SKILL_DIR / "references" / name).read_text(encoding="utf-8")


def test_the_outline_splits_first_and_documents_the_files_column_and_the_pilot_line():
    outline = _ref("outline.md")
    for phrase in ("Split first", "used together", "cannot be tried without", "| files |", "Pilot: 01–03", "will not show", "Stage length is guidance"):
        assert phrase in outline, phrase
    assert "stages (ช่วง) of 3–5" not in outline


def test_the_playground_has_one_file_the_learner_edits_unless_the_row_says_more():
    playground = _ref("playground.md")
    assert "one file the learner edits" in playground.lower() and "too-many-files" in playground
    assert "never has to open another file" in playground


def test_the_pilot_is_built_one_chapter_at_a_time_and_ends_with_a_final_pattern():
    pilot = _ref("pilot-and-pattern.md")
    for phrase in ("one at a time", "ramp", "Status: final", "how a chapter gets harder", "applied back", "--pilot"):
        assert phrase in pilot, phrase


def test_the_skill_resumes_the_pilot_by_the_script_and_waves_follow_the_pilot_chapters():
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "course_md.py <course_dir> --pilot" in skill and "chapter 01 not `done`" not in skill
    waves = _ref("waves.md")
    assert "chapter 01 is the example of each" not in waves and "pilot chapters" in waves


def test_the_new_scripts_are_named_where_they_are_used():
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    pilot = _ref("pilot-and-pattern.md")
    waves = _ref("waves.md")
    assert "<skill>/scripts/wrong_answers.py" in skill and "<skill>/scripts/pilot_ramp.py" in skill
    assert "apply_unit.py <course_dir> skeleton" in skill
    assert "wrong_answers.py" in pilot and "pilot_ramp.py" in pilot and "skeleton" in pilot
    assert "wrong_answers.py" in waves and "units/<NN>/wrong/" in waves


def test_the_pilot_no_longer_asks_for_the_copy_aside_procedure_by_hand():
    pilot = _ref("pilot-and-pattern.md")
    assert "copy `units/NN/main/` aside" not in pilot


def test_a_check_reads_the_form_and_is_tried_with_the_classic_mistakes():
    playground = _ref("playground.md")
    for phrase in ("the form", "classic mistakes", "units/NN/wrong/", "reported once", "skeleton unit", "A demonstration is labelled", "loadError", "node --check", "an awaiting variant", "must ask for more than a copy"):
        assert phrase in playground, phrase


def test_the_outline_makes_every_row_use_only_what_earlier_rows_teach_and_keeps_ideas_few():
    outline = _ref("outline.md")
    for phrase in ("Read each row as the learner", "under test", "pilot_ramp.py", "two ideas"):
        assert phrase in outline, phrase


def test_a_chapter_edits_one_file_and_the_other_side_of_a_pair_is_given():
    outline = _ref("outline.md")
    playground = _ref("playground.md")
    for phrase in ("files the learner edits", "ready-made", "one chapter edits the server", "the next edits the client"):
        assert phrase in outline, phrase
    for phrase in ("one file the learner edits", "given files", "the README says which file to open"):
        assert phrase in playground, phrase
    assert "one file per chapter** by default" not in playground
    assert "taught one step at a time (the server alone, then the client, then both)" not in outline


def test_a_chapter_has_one_exercise_by_default():
    playground = _ref("playground.md")
    outline = _ref("outline.md")
    assert "one exercise by default" in playground and "about three" not in playground
    assert "one command, one exercise" in outline


def test_the_split_test_asks_for_a_visible_effect_and_the_copy_note_is_described():
    assert "see its effect when they run it" in _ref("outline.md")
    assert "prints a note when an answer of three or more lines" in _ref("playground.md")


def test_the_wave_rules_name_the_skeleton_readme_rows_and_the_pilot_approval():
    waves = _ref("waves.md")
    assert "add their rows with `apply_unit.py <course_dir> skeleton`" in waves
    assert "The pilot's approval stands in for the approval of a wave chapter's plan" in waves
    assert "the pilot is not final while it names any" in _ref("pilot-and-pattern.md")
