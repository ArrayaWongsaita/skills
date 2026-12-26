import shutil

import pytest

from conftest import AREAS, CART, FLOW, Project
from test_choose import stopped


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
    project.write("e2e/pages/cart.ts")
    project.only_changed(["cart.spec.ts"])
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
    project.write("e2e/pages/cart.ts")
    project.write("e2e/data/people.json")
    project.only_changed(["cart.spec.ts"])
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
