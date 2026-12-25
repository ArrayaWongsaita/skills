import re
from pathlib import Path


def _read(skill_dir, rel):
    return (skill_dir / rel).read_text(encoding="utf-8")


def test_slides_md_names_every_layout_and_figure_of_the_template(skill_dir):
    slides = _read(skill_dir, "references/slides.md")
    layouts = re.findall(r"^export function (\w+)\(", _read(skill_dir, "template/src/components/layouts.tsx"), re.M)
    figures = re.findall(r"^export function (\w+)\(", _read(skill_dir, "template/src/components/figures.tsx"), re.M)
    assert len(layouts) >= 20 and len(figures) == 7
    missing = [name for name in [*layouts, *figures] if name != "Field" and f"`{name}`" not in slides]
    assert missing == []


def test_plan_list_md_states_the_budgets_the_check_page_enforces(skill_dir):
    constants = dict(re.findall(r"^export const (\w+) = (\d+);", _read(skill_dir, "template/src/check/budgets.ts"), re.M))
    assert set(constants) == {"TOPIC_NOTE_FROM", "PROSE_MAX_THAI", "PROSE_MAX_OTHER"}  # no slide-count limit comes back unnoticed
    line = f"<!-- budgets: topic note {constants['TOPIC_NOTE_FROM']} · prose th {constants['PROSE_MAX_THAI']} · prose other {constants['PROSE_MAX_OTHER']} -->"
    assert line in _read(skill_dir, "references/plan-list.md")


def test_no_brief_puts_a_limit_on_the_number_of_slides(skill_dir):
    for rel in ("SKILL.md", "references/plan-list.md", "references/slides.md", "references/research.md", "references/check-and-revise.md"):
        text = _read(skill_dir, rel)
        for phrase in ("at most 3 slides", "at most 9 slides", "at most 40", "Fewer slides is better", "9 slides allow", "merge slides"):
            assert phrase not in text, f"{rel}: {phrase}"


def test_every_reference_starts_with_a_heading_and_says_who_reads_it(skill_dir):
    for path in sorted((skill_dir / "references").glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("# "), path.name
        assert lines[2].startswith("Read this"), f"{path.name}: line 3 must say when to read it"


def test_the_briefs_name_the_commands_the_scripts_really_have(skill_dir):
    text = _read(skill_dir, "SKILL.md") + _read(skill_dir, "references/check-and-revise.md")
    for flag in ("--part", "--slug", "--part-title", "--sync-count", "--language", "--title"):
        assert flag in text, flag
    # A flag is checked against the script named on its line: sync_listings.py when it is named, else scaffold.py.
    for line in text.splitlines():
        script = next((name for name in ("sync_listings.py", "screenshots.mjs", "walk_part.py") if name in line), "scaffold.py")
        source = _read(skill_dir, "template/scripts/screenshots.mjs" if script == "screenshots.mjs" else f"scripts/{script}")
        quote = "'" if script == "screenshots.mjs" else '"'
        for flag in re.findall(r"(?<![-\w])(--[a-z][a-zA-Z-]*)", line):
            if flag in {"--dir", "--strictPort", "--port", "--headless", "--screenshot", "--window-size", "--virtual-time-budget", "--dump-dom", "--force-prefers-reduced-motion"}:
                continue
            assert f"{quote}{flag}{quote}" in source, f"{flag} is not a {script} option"


def test_a_part_with_a_playground_takes_its_code_from_sync_listings(skill_dir):
    slides = _read(skill_dir, "references/slides.md")
    for needle in ("sync_listings.py", "part-NN.sources.json", "...playgroundListings", "playgroundOutputs", "never edit that file"):
        assert needle in slides, needle
    assert "sync_listings.py <course_dir> --part <N> --check" in _read(skill_dir, "references/check-and-revise.md")


def test_the_briefs_say_to_number_slides_in_the_order_they_run_and_to_renumber(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    assert "in the order the slides run" in plan and "renumber" in plan
    assert "renumber" in _read(skill_dir, "references/slides.md")
    assert "`id-order`" in _read(skill_dir, "references/check-and-revise.md")
    # An Answer's `revisit` names a slide by id, so a renumber that leaves it alone sends the learner to the wrong slide.
    slides = _read(skill_dir, "references/slides.md")
    assert "update every `revisit` that names a renumbered id" in slides and "update every `revisit` that names a renumbered id" in plan
    assert "renumber the plan rows the same way" in slides


def test_slides_md_says_how_long_an_anatomy_piece_may_be(skill_dir):
    slides = _read(skill_dir, "references/slides.md")
    assert "cut a longer call into more pieces" in slides
    assert "does not count toward the slide's text" in slides


def test_slides_md_says_never_to_put_a_label_on_a_hachure_fill(skill_dir):
    slides = _read(skill_dir, "references/slides.md")
    assert "never put a label on a hachure fill" in slides.lower()
    assert "`fillOpacity`" in slides


def test_the_preview_refuses_a_busy_port(skill_dir):
    check = _read(skill_dir, "references/check-and-revise.md")
    assert "--strictPort" in check and "`course`" in check


def test_the_plan_says_a_two_idea_topic_is_two_topics(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    shape = plan[plan.index("## What a Part looks like"):plan.index("## The budgets")]
    assert "two ideas" in shape and "two topics" in shape


def test_the_plan_splits_first_and_merges_only_what_cannot_be_tried_alone(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    rule = plan[plan.index("## Split first"):plan.index("## The budgets")]
    for phrase in ("split", "used together", "cannot be tried without", "option or flag"):
        assert phrase in rule, phrase
    parts = next(line for line in plan.splitlines() if "**parts**" in line)
    assert "merge" not in parts  # a topic with many parts is split, not squeezed


def test_a_small_part_has_one_topic_and_one_slide_opening_and_closing(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    small = plan[plan.index("## A small Part"):plan.index("## Split first")]
    assert "one topic" in small and "one slide" in small and "no divider" in small


def test_the_plan_covers_everything_the_learner_must_understand(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    research = _read(skill_dir, "references/research.md")
    assert "## Coverage" in plan and "no slide" in plan  # a plan with an uncovered item is not complete
    assert "Must understand" in research and "Coverage" in research


def test_the_budget_lists_what_the_check_page_counts(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    budgets = plan[plan.index("## The budgets"):plan.index("## Rules for the content")]
    for word in ("notice", "symptom", "cause", "fix", "takeaway", "not a code block"):
        assert word in budgets, word


def test_screenshots_have_one_folder_and_wait_for_a_settled_slide(skill_dir):
    check = _read(skill_dir, "references/check-and-revise.md")
    assert "`<work>/screenshots/`" in check and "web/scripts/screenshots.mjs" in check  # no browser tool needed
    script = _read(skill_dir, "template/scripts/screenshots.mjs")
    assert "prefers-reduced-motion" in script and "document.fonts.ready" in script
    assert "clipped-text" in check and "outputLines" in _read(skill_dir, "references/slides.md")


def test_the_text_budget_says_inline_code_counts(skill_dir):
    assert "Inline code in a sentence (`<C>`) counts" in _read(skill_dir, "references/plan-list.md")


def test_slides_warn_that_a_line_number_excerpt_moves(skill_dir):
    assert "pick a line that can move by its text with `has:`" in _read(skill_dir, "references/slides.md")


def test_the_check_reference_explains_split_piece(skill_dir):
    assert "`split-piece`" in _read(skill_dir, "references/check-and-revise.md")


def test_course_notes_belong_to_the_foreman_in_a_course_builder_course():
    text = (Path(__file__).resolve().parents[1] / "references" / "check-and-revise.md").read_text(encoding="utf-8")
    assert "`course-notes.md` is the foreman's" in text


def test_the_check_reference_names_the_slides_table_and_the_done_marker_and_the_wave_build():
    text = (Path(__file__).resolve().parents[1] / "references" / "check-and-revise.md").read_text(encoding="utf-8")
    assert "`table[data-slides]`" in text and 'data-done="true"' in text
    assert "build into your own folder instead" in text


def test_plan_list_md_plans_the_story_before_the_slides(skill_dir):
    text = _read(skill_dir, "references/plan-list.md")
    for needle in ("Where they get stuck", "stuck point", "Start:", "Order:", "route of each hard idea"):
        assert needle in text, needle


def test_the_closing_leads_on_and_has_no_playground_steps(skill_dir):
    text = _read(skill_dir, "references/plan-list.md")
    assert "how to do the chapter" not in text.lower()
    assert "how-to slides" not in text
    closing = text.split("- **Closing:**", 1)[1].split("\n", 1)[0]
    assert "solutions" not in closing and "git show" not in closing
    assert "next Part" in closing


def test_plan_list_md_asks_for_real_situations_and_real_misunderstandings(skill_dir):
    text = _read(skill_dir, "references/plan-list.md")
    for needle in ("real situation", "wrong_answers.py", "predict"):
        assert needle in text, needle


def test_the_interview_asks_what_the_learner_has_met_before(skill_dir):
    text = _read(skill_dir, "references/interview.md")
    assert "have met before" in text and "running comparison" not in text


def test_check_and_revise_reads_the_part_as_a_newcomer_with_four_lists(skill_dir):
    text = _read(skill_dir, "references/check-and-revise.md")
    assert "newcomer" in text and "no subagent" in text.lower()
    for letter in ("(a)", "(b)", "(c)", "(d)"):
        assert letter in text, letter
    assert "running comparison" not in text and "declared" in text


def test_the_newcomer_reader_gets_the_stuck_questions_and_also_hunts_contradictions(skill_dir):
    text = _read(skill_dir, "references/check-and-revise.md")
    assert "(e)" in text and "contradicts" in text
    assert "stuck" in text.split("## Read it as a newcomer", 1)[1].split("## Give the user", 1)[0].lower()


def test_the_sources_slide_has_a_plain_title_and_no_run_notes(skill_dir):
    text = _read(skill_dir, "references/plan-list.md")
    assert "plain title" in text and "never on the slide" in text


def test_a_one_topic_concept_part_puts_its_questions_at_the_end_of_the_topic(skill_dir):
    assert "concept Part" in _read(skill_dir, "references/plan-list.md")


def test_a_part_of_a_course_takes_the_learners_world_from_course_md_and_a_concept_chapter_has_no_playground(skill_dir):
    text = _read(skill_dir, "references/interview.md")
    part = text.split("## A Part of a course", 1)[1]
    assert "Learner's world:" in part
    assert "A `concept` chapter has no code" in part


def test_the_next_part_link_cannot_cover_the_pager_on_a_phone(skill_dir):
    css = _read(skill_dir, "template/src/theme/base.css")
    block = css.split(".rs-nav-next-part {", 1)[1].split("}", 1)[0]
    assert "max-width" in block and "text-overflow: ellipsis" in block


def test_check_and_revise_names_the_findings_table_and_a_free_port_first(skill_dir):
    text = _read(skill_dir, "references/check-and-revise.md")
    assert "table[data-findings]" in text
    assert "a free port" in text and "lsof" not in text.split("## The check page", 1)[0].split("## Build", 1)[1]


def test_check_and_revise_reads_five_lists_and_does_not_need_a_second_model(skill_dir):
    text = _read(skill_dir, "references/check-and-revise.md")
    assert "five lists" in text and "four lists" not in text
    assert "when you can choose a model" in text


def test_the_skill_md_turns_check_on_for_a_concept_chapter(skill_dir):
    assert "or the chapter is a `concept` chapter of a course, `check`" in _read(skill_dir, "SKILL.md")


def test_the_plan_splits_a_how_to_over_two_slides(skill_dir):
    text = _read(skill_dir, "references/plan-list.md")
    assert "(1/2)" in text and "Example" in text.split("parts", 1)[1]


def test_slides_name_things_by_their_real_terms_and_use_no_analogy(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    assert "**Real names.**" in plan and "no analogy" in plan
    for name in ("references/plan-list.md", "references/research.md", "references/interview.md", "references/check-and-revise.md", "SKILL.md"):
        assert "running comparison" not in _read(skill_dir, name), name
    assert "- Analogy:" not in _read(skill_dir, "references/research.md")


def test_there_is_no_warnings_section_and_behaviour_is_explained_where_it_belongs(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    assert "**No warnings section.**" in plan and "left out" in plan
    shape = plan[plan.index("## What a Part looks like"):plan.index("## The budgets")]
    assert "**watchout**" not in shape and "ต่อไป:" not in shape
    assert "watchout" not in _read(skill_dir, "SKILL.md")


def test_the_plan_shows_real_code_early_declares_every_name_and_runs_every_claim(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    for phrase in ("**Words first.**", "**Real code early.**", "**Nothing from nowhere.**", "**Run every claim.**", "whole program"):
        assert phrase in plan, phrase


def test_the_scaffold_report_is_read_for_warnings(skill_dir):
    assert "warnings" in _read(skill_dir, "SKILL.md") + _read(skill_dir, "references/check-and-revise.md")


def test_the_briefs_run_plan_check_before_the_plan_is_shown_and_after_each_edit(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    assert "plan_check.py" in plan and "before you show" in plan
    assert "plan_check.py" in _read(skill_dir, "SKILL.md")


def test_a_how_to_over_two_slides_uses_the_start_prop(skill_dir):
    assert "`start`" in _read(skill_dir, "references/plan-list.md")


def test_check_and_revise_md_splits_a_delegated_build_into_turns_by_the_file_that_marks_each_stage_done(skill_dir):
    text = _read(skill_dir, "references/check-and-revise.md")
    section = text[text.index("## Handing the build to a worker"):text.index("## Build")]
    for mark in ("part-NN.tsx", "`problem`", "picture-read.md", "newcomer-read.md", "one turn per stage"):
        assert mark in section, mark


def test_research_md_does_not_ask_for_more_topics_than_the_plan_does(skill_dir):
    research = _read(skill_dir, "references/research.md")
    assert "3 to 5 topics" not in research and "one topic" in research
    assert "3 to 5 topics" not in _read(skill_dir, "references/interview.md")


def test_a_program_on_the_slides_runs_as_shown_and_no_slide_talks_about_slides(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    for phrase in ("copy, run", "every input it reads", "**For the reader, not the author.**", "take no `visual`"):
        assert phrase in plan, phrase


def test_the_newcomer_reader_sees_the_code_the_slides_show(skill_dir):
    section = _read(skill_dir, "references/check-and-revise.md").split("## Read it as a newcomer", 1)[1].split("## Give the user", 1)[0]
    assert "no code listings" not in section and "the code and output each slide shows" in section
    assert "`slide-id`" in _read(skill_dir, "references/check-and-revise.md")


def test_a_quoted_error_comes_with_the_code_that_printed_it_and_not_as_a_warnings_page(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    assert "shows the lines that produced it" in plan and "not the `Error` layout" in plan
    assert "`Error` for a real error message" not in plan


def test_a_short_program_is_one_slide_and_the_room_is_not_understated(skill_dir):
    slides = _read(skill_dir, "references/slides.md")
    assert "about 5 rows of code" not in slides and "about 11 rows of code and output together" in slides
    assert "up to about 9 lines" in _read(skill_dir, "references/plan-list.md")


def test_what_a_part_does_when_misused_is_shown_with_code_and_only_for_the_case_that_ran(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    parts = plan.split("**parts**", 1)[1].split("**example**", 1)[0]
    assert "shown, not told" in parts and "`Example`" in parts
    assert "the case you ran" in parts


def test_the_check_page_lays_a_desktop_slide_out_at_the_size_the_deck_draws_it_in_a_720px_window(skill_dir):
    css = _read(skill_dir, "template/src/theme/base.css")
    chrome = int(re.search(r"\.rs-desktop \.rs-stage \{\s*width: min\(100%, calc\(\(100vh - (\d+)px\) \* 16 / 9\)\)", css)[1])
    width, height = re.search(r"data-frame='desktop'\] \.rs-stage \{\s*width: (\d+)px;\s*height: (\d+)px;", css).groups()
    assert (int(width), int(height)) == ((720 - chrome) * 16 // 9, 720 - chrome)


def test_the_whole_program_repeats_its_helpers_and_shows_no_path_of_the_authors_machine(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    example = plan.split("**example**", 1)[1].split("**No warnings section.**", 1)[0]
    assert "written out again" in example
    assert "path of your machine" in plan
    assert "after your last edit" in _read(skill_dir, "references/check-and-revise.md")

def test_a_delegated_build_has_someone_who_approves_and_a_place_for_a_notice(skill_dir):
    plan = _read(skill_dir, "references/plan-list.md")
    assert "Any other delegated build" in plan and "never approves its own plan" in plan
    assert "| picture | notice |" in plan
    assert "coordinator approves" in _read(skill_dir, "SKILL.md")
    assert "Never write it about yourself" in _read(skill_dir, "references/slides.md")


def test_any_chapter_may_have_a_prediction_and_its_picture_hides_the_answer(skill_dir):
    assert "**One prediction in any chapter.**" in _read(skill_dir, "references/plan-list.md")
    assert "`hide` prop" in _read(skill_dir, "references/slides.md")


def test_the_briefs_record_output_from_a_terminal_and_say_choices_are_lettered(skill_dir):
    assert "from a terminal, not through a pipe" in _read(skill_dir, "references/research.md")
    slides = _read(skill_dir, "references/slides.md")
    assert "lettered a, b, c" in slides and "`command?`" in slides


def test_the_check_reference_explains_every_finding_the_page_can_report(skill_dir):
    kinds = re.search(r"export type FindingKind = ([^;]+);", _read(skill_dir, "template/src/check/findings.ts")).group(1)
    check = _read(skill_dir, "references/check-and-revise.md")
    unexplained = [kind for kind in re.findall(r"'([\w-]+)'", kinds) if f"`{kind}`" not in check]
    assert set(unexplained) <= {"font-missing", "console-error", "highlight"}  # their detail says all there is
    assert "walk_part.py --url" in check
