def run(project, *args):
    # Vitest leaves out the names of passed tests when an agent runs it.
    return project.run("unit-changed", *args, "--", "--reporter=verbose")


def test_a_change_two_imports_away_runs_the_tests_that_use_it(project):
    project.add("src/rates.ts")
    result = run(project)
    assert result.returncode == 0, result.stdout
    assert "discount.test.ts" in result.stdout and "other.test.ts" not in result.stdout


def test_a_file_that_no_test_reaches_is_named(project):
    project.write("src/new.ts", "export const a = 1;\n")
    project.add("src/rates.ts")
    result = run(project)
    assert result.returncode == 0
    assert "  src/new.ts" in result.stdout and "  src/rates.ts" not in result.stdout and "3 passed" in result.stdout


def test_code_without_any_test_does_not_pass(project):
    project.write("src/new.ts", "export const a = 1;\n")
    result = run(project)
    assert result.returncode == 2 and "src/new.ts" in result.stdout


def test_a_data_file_is_named(project):
    project.write("src/rates.json", "{}")
    result = run(project)
    assert result.returncode == 2 and "src/rates.json" in result.stdout


def test_nothing_changed(project):
    result = run(project)
    assert result.returncode == 2 and "--since" in result.stdout


def test_since_takes_commits_and_open_work(project):
    project.git("switch", "-q", "-c", "feature")
    project.add("src/rates.ts")
    project.commit()
    project.add("src/other.test.ts")
    assert "discount.test.ts" not in run(project).stdout
    result = run(project, "--since", "main")
    assert result.returncode == 0 and "discount.test.ts" in result.stdout and "other.test.ts" in result.stdout


def test_wrong_use(project):
    for args, word in ((["--since", "nowhere"], "nowhere"), (["--since"], "--since"), (["--sinse", "main"], "--sinse")):
        result = run(project, *args)
        assert result.returncode == 2 and word in result.stdout and "    at " not in result.stdout


def test_a_failing_test_gives_its_exit_code(project):
    project.write("src/rates.ts", "export const RATE = 20;\n")
    assert run(project).returncode == 1


def test_only_a_document_changed(project):
    project.write("README.md", "x")
    result = run(project)
    assert result.returncode == 0 and "Nothing to run" in result.stdout


def test_a_forgotten_only_fails(project):
    text = (project.root / "src/discount.test.ts").read_text()
    project.write("src/discount.test.ts", text.replace('test("another', 'test.only("another'))
    assert run(project).returncode == 1


def test_a_deleted_file_does_no_harm(project):
    (project.root / "src/other.test.ts").unlink()
    project.add("src/rates.ts")
    assert run(project).returncode == 0


def test_arguments_after_two_dashes_go_to_vitest(project):
    project.add("src/rates.ts")
    result = project.run("unit-changed", "--", "--reporter=verbose", "-t", "another code")
    assert "another code is refused" in result.stdout and "1 passed | 2 skipped" in result.stdout
