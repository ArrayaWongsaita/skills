from conftest import SKILL_DIR


def _ref(name: str) -> str:
    return (SKILL_DIR / "references" / name).read_text(encoding="utf-8")


def test_the_outline_brief_explains_the_chapter_kinds():
    text = _ref("outline.md")
    assert "`kind`" in text and "`concept`" in text and "`practice`" in text
    assert "a check can fail" in text
    assert "more than a third" in text
    assert "capstone" in text


def test_the_outline_brief_has_no_chapter_limit_and_only_the_user_cuts():
    text = _ref("outline.md")
    assert "Only the user cuts" in text
    assert "the chapters that build on it" in text
    assert "A stage has 3–5 chapters" not in text
    assert "guidance" in text


def test_the_playground_brief_marks_a_concept_chapters_readme_row():
    assert "slides only" in _ref("playground.md")


def test_the_pilot_brief_has_a_story_section_and_no_playground_steps_in_the_closing():
    text = _ref("pilot-and-pattern.md")
    assert "story section" in text
    assert "The Closing shows how to do the chapter" not in text
    assert "how-to slides" not in text


def test_the_waves_brief_covers_concept_units_the_story_section_and_the_slide_worker():
    text = _ref("waves.md")
    assert "slides only" in text and "story section" in text and "strongest model" in text


def test_skill_md_knows_the_concept_status_path():
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "`concept`" in text and "without `review`" in text


def test_the_outline_brief_says_what_a_concept_row_practises_and_in_the_courses_language():
    text = _ref("outline.md")
    assert "what the learner can explain afterwards" in text and "the language of the course" in text


def test_the_pilot_brief_has_a_concept_branch():
    text = _ref("pilot-and-pattern.md")
    assert "A `concept` chapter skips steps 2 to 5" in text


def test_the_wave_brief_and_the_foreman_have_a_concept_branch():
    text = _ref("waves.md")
    assert "A `concept` chapter's brief" in text
    assert "A `concept` chapter skips steps 0, 1, 2 and 4" in text


def test_the_wave_brief_gives_the_story_section_and_does_not_let_the_worker_rewrite_it():
    text = _ref("waves.md")
    assert "Its Story section is already written" in text and "do not rewrite it" in text


def test_the_course_interview_asks_for_the_learners_world_and_writes_it_to_course_md():
    text = _ref("interview.md")
    assert "learner's world" in text and "`Learner's world:`" in text


def test_the_outline_brief_says_how_to_separate_ideas_and_accepts_a_dash_in_files():
    text = _ref("outline.md")
    assert "Separate the ideas of `practises` with a comma or `·`" in text
    assert "`–` in the `files` cell" in text


def test_the_head_of_course_md_has_a_constraints_key_the_playground_reads():
    assert "`Constraints:`" in _ref("interview.md") and "`Constraints:`" in _ref("playground.md")


def test_the_playground_brief_says_run_all_exits_zero_with_no_chapter_and_names_both():
    text = _ref("playground.md")
    assert "only once a chapter folder exists" in text and "units/skeleton/both/" in text
