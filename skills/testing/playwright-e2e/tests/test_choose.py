from pathlib import Path

import pytest

from conftest import AREAS, CART, FLOW


def stopped(project, result, *words):
    """The script ended before a run, and said why."""
    assert result.returncode == 2, result.stderr
    assert project.ran() is None
    for word in words:
        assert word in result.stderr
    assert "    at " not in result.stderr  # a reason, not a stack trace


def test_a_change_in_an_area_runs_the_tests_with_its_tag(project):
    project.write("app/checkout/page.tsx")
    result = project.run()
    assert result.returncode == 0, result.stderr
    assert project.ran()["list"] == [FLOW]
    assert "app/checkout/page.tsx" in result.stderr and "@checkout" in result.stderr
    assert not Path(project.ran()["file"]).exists()


def test_two_areas_run_each_test_once(project):
    project.write("app/cart/page.tsx")
    project.write("app/checkout/page.tsx")
    project.run()
    assert project.ran()["list"] == [CART, FLOW]


def test_an_area_by_name_needs_no_change(project):
    stopped(project, project.run("@nope"), "@nope", "@cart", "@checkout", "@main")
    assert project.run("@cart").returncode == 0
    assert project.ran()["list"] == [CART, FLOW]


def test_an_area_together_with_since_is_wrong_use(project):
    stopped(project, project.run("@cart", "--since", "main"), "--since")
    stopped(project, project.run("--nope"), "--nope")
    stopped(project, project.run("--since"), "--since")


def test_brackets_in_a_path_are_letters(project):
    project.areas(areas={**AREAS, "@cart": ["app/(shop)/[id]/**"]})
    project.write("app/(shop)/[id]/page.tsx")
    assert project.run().returncode == 0
    assert project.ran()["list"] == [CART, FLOW]
    project.playwright.joinpath("ran.json").unlink()
    project.write("app/(shop)/i/page.tsx")
    stopped(project, project.run(), "app/(shop)/i/page.tsx")


@pytest.mark.parametrize("pattern, path, fits", [
    ("docs/**", "docs/a/b.txt", True), ("**/*.md", "a.md", True), ("**/*.md", "x/a.md", True), ("app/*.tsx", "app/a.tsx", True),
    ("app/*.tsx", "app/b/a.tsx", False), ("lib/auth.ts", "lib/auth.ts", True), ("lib/auth.ts", "lib/authXts", False),
    ("lib/auth.ts", "lib/auth.ts.bak", False), ("app/**/page.tsx", "app/page.tsx", True), ("app/**/page.tsx", "app/a/b/page.tsx", True)])
def test_patterns(project, pattern, path, fits):
    project.areas(areas=AREAS, ignore=[pattern])
    project.write(path)
    assert project.run().returncode == (0 if fits else 2)


def test_an_unknown_file_stops_before_a_run(project):
    project.write("lib/new.ts")
    project.write("app/cart/page.tsx")
    stopped(project, project.run(), "lib/new.ts", "areas.json")


def test_ignored_files_only(project):
    project.write("docs/a.txt")
    project.write("README.md")
    result = project.run()
    assert result.returncode == 0 and project.ran() is None
    assert "nothing to run" in result.stderr.lower()


def test_a_test_without_an_area_stops(project):
    tests = project.state["tests"]
    project.tests([*tests, {"file": "a.spec.ts", "title": "none", "tags": []}, {"file": "b.spec.ts", "title": "other", "tags": ["slow"]}])
    stopped(project, project.run("@cart"), "a.spec.ts › none", "b.spec.ts › other")
    project.tests(tests)
    project.areas(setupProjects=[])
    stopped(project, project.run("@cart"), "login.setup.ts › signs in", "setupProjects")


def test_a_tag_that_is_no_area_is_fine_beside_one(project):
    project.tests([{"file": "cart.spec.ts", "title": "adds", "tags": ["cart", "slow"]}])
    assert project.run("@cart").returncode == 0


def test_an_area_without_tests(project):
    project.tests([{"file": "cart.spec.ts", "title": "adds", "tags": ["cart"]}])
    project.write("app/cart/page.tsx")
    project.write("app/checkout/page.tsx")
    stopped(project, project.run(), "@checkout")


def test_a_test_file_that_does_not_compile(project):
    project.errors(["Cannot find module './nope'"])
    stopped(project, project.run("@cart"), "Cannot find module './nope'")


def test_playwright_is_not_installed(project):
    (project.playwright / "package.json").unlink()
    (project.playwright / "cli.js").unlink()
    stopped(project, project.run("@cart"), "@playwright/test")


def test_the_exit_code_is_that_of_playwright(project):
    (project.playwright / "exit-code").write_text("1")
    assert project.run("@cart").returncode == 1


def test_arguments_after_two_dashes_go_to_the_run(project):
    project.run("@cart", "--config", "x.ts", "--", "--", "--headed")
    assert "--headed" in project.ran()["args"] and "--" not in project.ran()["args"]
    assert "--config=x.ts" in project.ran()["args"]
    assert all("--config=x.ts" in args for args in project.listings())


def test_odd_titles_stay_as_they_are(project):
    project.tests([{"file": "cart.spec.ts", "title": "pays -> gets #1 > two", "tags": ["cart"], "suites": ["group"]},
                   {"file": "cart.spec.ts", "title": "plain", "tags": ["cart"], "project": ""}])
    project.run("@cart")
    assert project.ran()["list"] == ["[chromium] › cart.spec.ts › group › pays -> gets #1 > two", "cart.spec.ts › plain"]


@pytest.mark.parametrize("text, reason", [
    (None, "areas.json"), ("{", "JSON"), ('{"areas": {"@cart": []}, "ignored": []}', "ignored"), ('{"areas": {"cart": []}}', "@"),
    ('{"areas": {"@cart": "app/**"}}', "@cart"), ('{"ignore": []}', "areas")])
def test_a_map_that_is_wrong(project, text, reason):
    if text is None:
        (project.root / "e2e/areas.json").unlink()
    else:
        project.write("e2e/areas.json", text)
    stopped(project, project.run("@cart"), "areas.json", reason)


def test_last_failed_goes_to_the_run(project):
    project.last_failed(["buys"])
    assert project.run("@cart", "--last-failed").returncode == 0
    assert "--last-failed" in project.ran()["args"]


def test_arguments_that_leave_no_test_stop(project):
    stopped(project, project.run("@cart", "--last-failed"), "--last-failed")


def test_a_group_without_a_title_runs(project):
    project.tests([{"file": "cart.spec.ts", "title": "adds", "tags": ["cart"], "suites": ["", "group"]}])
    assert project.run("@cart").returncode == 0
    assert project.ran()["list"] == ["[chromium] › cart.spec.ts › group › adds"]


@pytest.mark.parametrize("title", ["ends with a space ", "two\nlines", "has a › in it"])
def test_a_title_that_playwright_would_not_find_stops(project, title):
    project.tests([*project.state["tests"], {"file": "cart.spec.ts", "title": title, "tags": ["cart"]}])
    stopped(project, project.run("@cart"), title.split("\n")[0].strip())


def test_a_forgotten_only_does_not_narrow_the_run(project):
    project.run("@cart")
    assert "--forbid-only" in project.ran()["args"]
