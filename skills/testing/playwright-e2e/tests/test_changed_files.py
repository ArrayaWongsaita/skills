import shutil

import pytest

from conftest import AREAS, CART, FLOW, Project
from test_choose import stopped


def helper(project, path="e2e/pages/cart.ts", specifier="./pages/cart"):
    """A changed helper of cart.spec.ts."""
    project.write("e2e/cart.spec.ts", f'import {{ x }} from "{specifier}";\n')
    project.commit()
    project.write(path)
    project.only_changed(["cart.spec.ts"])


def test_nothing_changed_is_an_error(project):
    stopped(project, project.run(), "--since")


def test_since_takes_commits_and_open_work(project):
    project.git("switch", "-q", "-c", "feature")
    project.write("app/cart/page.tsx")
    project.commit()
    project.git("switch", "-q", "main")
    project.write("lib/auth.ts")
    project.commit()
    project.git("switch", "-q", "feature")
    project.write("app/checkout/page.tsx")
    result = project.run("--since", "main")
    assert result.returncode == 0 and project.ran()["list"] == [CART, FLOW]
    assert "app/cart/page.tsx" in result.stderr and "app/checkout/page.tsx" in result.stderr and "lib/auth.ts" not in result.stderr


def test_an_unknown_ref_is_named(project):
    stopped(project, project.run("--since", "nowhere"), "nowhere")


def test_new_and_deleted_app_files_count(project):
    project.write("app/cart/x.tsx")
    (project.root / "app/checkout/page.tsx").unlink()
    result = project.run()
    assert "app/cart/x.tsx: @cart" in result.stderr and "app/checkout/page.tsx: @checkout" in result.stderr


def test_a_moved_file_counts_in_both_places(project):
    project.git("mv", "app/cart/page.tsx", "app/checkout/moved.tsx")
    result = project.run()
    assert "app/cart/page.tsx: @cart" in result.stderr and "app/checkout/moved.tsx: @checkout" in result.stderr


def test_a_changed_spec_runs_all_of_it_and_nothing_else(project):
    project.write("e2e/cart.spec.ts")
    result = project.run()
    assert result.returncode == 0 and project.ran()["list"] == [CART]
    assert not any("--only-changed" in argument for args in project.listings() for argument in args)


def test_a_helper_runs_the_specs_that_import_it(project):
    helper(project)
    assert project.run().returncode == 0
    assert project.ran()["list"] == [CART]


def test_app_code_and_test_code_together(project):
    project.write("app/checkout/page.tsx")
    project.write("e2e/cart.spec.ts")
    project.run()
    assert project.ran()["list"] == [CART, FLOW]


@pytest.mark.parametrize("path", ["e2e/pages/cart.ts", "e2e/login.setup.ts", "e2e/data/people.json"])
def test_test_code_that_no_test_imports_needs_an_area(project, path):
    project.write(path)
    stopped(project, project.run(), path)
    project.areas(areas={**AREAS, "@main": [path]})
    assert project.run().returncode == 0
    assert project.ran()["list"] == [FLOW]


def test_a_data_file_is_named_although_a_helper_finds_tests(project):
    helper(project)
    project.write("e2e/data/people.json")
    stopped(project, project.run(), "e2e/data/people.json")


def test_a_snapshot_runs_its_spec(project):
    project.write("e2e/cart.spec.ts-snapshots/a.png")
    assert project.run().returncode == 0
    assert project.ran()["list"] == [CART]


def test_a_deleted_spec_alone(project):
    (project.root / "e2e/flow.spec.ts").unlink()
    project.tests([test for test in project.state["tests"] if test["file"] != "flow.spec.ts"])
    result = project.run()
    assert result.returncode == 0 and project.ran() is None
    assert "e2e/flow.spec.ts: deleted" in result.stderr


def test_a_project_inside_a_repository(tmp_path):
    project = Project(tmp_path / "all", "web")
    project.write("../packages/ui/a.ts")
    project.write("app/cart/page.tsx")
    stopped(project, project.run(), "  ../packages/ui/a.ts")
    project.areas(areas={**AREAS, "@checkout": ["../packages/ui/**"]})
    result = project.run()
    assert result.returncode == 0, result.stderr
    assert project.ran()["list"] == [CART, FLOW]


def test_it_runs_from_a_subfolder(project):
    project.write("app/cart/page.tsx")
    assert project.run(cwd="lib").returncode == 0


def test_a_file_name_in_thai_with_a_space(project):
    project.write("app/cart/ตะกร้า ใหม่.tsx")
    result = project.run()
    assert result.returncode == 0 and "app/cart/ตะกร้า ใหม่.tsx: @cart" in result.stderr


def test_no_git_and_no_commit(project):
    shutil.rmtree(project.root / ".git")
    stopped(project, project.run(), "git")
    assert project.run("@cart").returncode == 0
    project.playwright.joinpath("ran.json").unlink()
    project.git("init", "-q")
    stopped(project, project.run(), "commit")


@pytest.mark.parametrize("path, specifier", [
    ("e2e/pages/cart.ts", "./pages/cart.js"), ("e2e/pages/index.ts", "./pages"), ("e2e/pages/cart.ts", "@/pages/cart"), ("e2e/pages/cart.ts", "@pages/cart")])
def test_ways_to_import_a_helper(project, path, specifier):
    helper(project, path, specifier)
    assert project.run().returncode == 0
    assert project.ran()["list"] == [CART]


@pytest.mark.parametrize("first", ["./a", "@/e2e/a"])
def test_a_helper_of_a_helper(project, first):
    project.write("e2e/cart.spec.ts", f'import "{first}";\n')
    project.write("e2e/a.ts", 'export * from "./b";\n')
    project.commit()
    project.write("e2e/b.ts")
    project.only_changed(["cart.spec.ts"])
    assert project.run().returncode == 0


@pytest.mark.parametrize("path", ["e2e/login.setup.ts", "e2e/unused.ts", "e2e/pay.e2e.ts"])
def test_other_changed_test_code_does_not_answer_for_a_file(project, path):
    """--only-changed answers for all changes at once: a changed spec is no answer for a setup file."""
    helper(project)
    project.write("e2e/flow.spec.ts")
    project.write(path)
    project.only_changed(["cart.spec.ts", "flow.spec.ts"])
    stopped(project, project.run(), path)


def test_a_setup_file_that_a_spec_imports_still_needs_an_area(project):
    helper(project, "e2e/login.setup.ts", "./login.setup")
    stopped(project, project.run(), "e2e/login.setup.ts")


def test_a_changed_spec_in_an_area_runs_its_own_tests_too(project):
    project.areas(areas={**AREAS, "@cart": ["e2e/new.spec.ts"]})
    project.tests([*project.state["tests"], {"file": "new.spec.ts", "title": "signs", "tags": ["main"]}])
    project.write("e2e/new.spec.ts")
    project.run()
    assert "[chromium] › new.spec.ts › signs" in project.ran()["list"]


def test_an_area_wins_over_ignore(project):
    project.areas(areas={**AREAS, "@cart": ["content/**"]})
    project.write("content/terms.md")
    assert project.run().returncode == 0 and project.ran()["list"] == [CART, FLOW]


def test_what_was_not_looked_at_is_said(project):
    project.write("note.md")
    result = project.run()
    assert "note.md: ignored" in result.stderr and "--since" in result.stderr
    assert "--since" not in project.run("--since", "main").stderr


def test_a_deleted_setup_file_needs_an_area(project):
    (project.root / "e2e/login.setup.ts").unlink()
    stopped(project, project.run(), "e2e/login.setup.ts")


def test_tests_anywhere_in_the_project(project):
    project.test_dir("")
    helper(project)
    assert project.run().returncode == 0 and project.ran()["list"] == [CART]
    project.playwright.joinpath("ran.json").unlink()
    project.write("lib/new.ts")
    stopped(project, project.run(), "lib/new.ts")
