import plan_check

PLAN = """# Plan
Status: draft

## Story
Start: they use a chat tool.
Where they get stuck:
- "where does the answer come from"
The running comparison: a phone keyboard that suggests the next word; it stops fitting on paragraphs.

## Opening
| # | phase | layout | title | what the text says | picture |
|---|---|---|---|---|---|
| 1-001 | — | Cover | Title | goal | none |

## Topic
| # | phase | layout | title | what the text says | picture |
|---|---|---|---|---|---|
| 1-002 | know | Explain | A | text | flow |
| 1-003 | know | Explain | B | text | flow |

## Coverage
| must understand | slide |
|---|---|
| only text passes | 1-002 |
| the running comparison and where it stops fitting | 1-003 |

| stuck point | slide that answers it |
|---|---|
| "where does the answer come from" | 1-003 |
"""


def check(text):
    return plan_check.check(text)


def test_a_finished_plan_has_no_problems():
    assert check(PLAN) == []


def test_a_stuck_point_with_no_slide_is_a_problem():
    problems = check(PLAN.replace('| "where does the answer come from" | 1-003 |', '| "where does the answer come from" | |'))
    assert len(problems) == 1 and "stuck point" in problems[0] and "no slide" in problems[0]


def test_a_row_naming_a_slide_that_is_not_in_the_plan_is_a_problem():
    problems = check(PLAN.replace("| only text passes | 1-002 |", "| only text passes | 1-009 |"))
    assert len(problems) == 1 and "1-009" in problems[0]


def test_a_story_with_a_running_comparison_needs_a_coverage_row_for_it():
    problems = check(PLAN.replace("| the running comparison and where it stops fitting | 1-003 |\n", ""))
    assert len(problems) == 1 and "running comparison" in problems[0]


def test_a_story_that_says_there_is_no_running_comparison_needs_no_row():
    text = PLAN.replace("The running comparison: a phone keyboard that suggests the next word; it stops fitting on paragraphs.", "The running comparison: none, the Part is one picture.")
    text = text.replace("| the running comparison and where it stops fitting | 1-003 |\n", "")
    assert check(text) == []


def test_a_story_with_a_stuck_list_needs_the_stuck_table():
    text = PLAN.split("| stuck point")[0]
    problems = check(text)
    assert len(problems) == 1 and "stuck point" in problems[0]


def test_a_duplicate_or_a_gap_in_the_slide_ids_is_a_problem():
    assert any("1-002" in p and "twice" in p for p in check(PLAN.replace("| 1-003 | know", "| 1-002 | know")))
    assert any("1-004" in p and "gap" in p for p in check(PLAN.replace("| 1-003 | know", "| 1-004 | know").replace("| 1-003 |\n", "| 1-004 |\n")))


def test_an_old_plan_with_no_story_is_checked_for_its_tables_only():
    text = PLAN.split("## Opening", 1)[1]
    text = "# Plan\n\n## Opening" + text.replace("| the running comparison and where it stops fitting | 1-003 |\n", "")
    assert check(text) == []


def test_main_prints_ok_and_exits_zero_for_a_clean_plan(tmp_path, capsys):
    path = tmp_path / "plan.md"
    path.write_text(PLAN, encoding="utf-8")
    assert plan_check.main([str(path)]) == 0
    assert capsys.readouterr().out.strip() == "ok"


def test_main_exits_one_and_prints_each_problem(tmp_path, capsys):
    path = tmp_path / "plan.md"
    path.write_text(PLAN.replace("| only text passes | 1-002 |", "| only text passes | |"), encoding="utf-8")
    assert plan_check.main([str(path)]) == 1
    assert "problem" in capsys.readouterr().out
