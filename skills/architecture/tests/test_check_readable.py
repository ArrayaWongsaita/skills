import subprocess
import sys

import pytest

from check_readable import check_text, check_path


def codes(text: str) -> list[str]:
    return [finding.code for finding in check_text(text)]


@pytest.mark.parametrize("line", ["if (!order) return;", "const missing = !value;", "return !isReady(x);", "const id = order!.id;"])
def test_not_sign_is_reported(line):
    assert codes(line) == ["not"]


@pytest.mark.parametrize("line", ["if (order === null) {", "if (order == null) {", "if (a !== undefined) {", "if (a != null) {"])
def test_null_comparison_is_reported(line):
    assert codes(line) == ["null-compare"]


def test_ternary_is_reported():
    assert codes("const label = isPaid ? 'paid' : 'open';") == ["ternary"]


@pytest.mark.parametrize("line", ["// note", "/* note */", " * note", "const a = 1; // why"])
def test_comment_is_reported(line):
    assert codes(line) == ["comment"]


@pytest.mark.parametrize(
    "line",
    ["if (a !== b) {", "if (a != b) {", "const x = order?.id ?? fallback;", "type A = { name?: string };", "const text = \"wow! really === null ? \";", "if (isMissing(order)) {"],
)
def test_clean_lines_are_not_reported(line):
    assert codes(line) == []


def test_finding_has_line_number_and_message():
    [finding] = check_text("const a = 1;\nif (!a) {\n")
    assert finding.line == 2
    assert "named" in finding.message


def test_predicate_spec_and_node_modules_are_skipped(tmp_path):
    bad = "if (!a) {}\n"
    (tmp_path / "is-missing.predicate.ts").write_text(bad)
    (tmp_path / "a.spec.ts").write_text(bad)
    (tmp_path / "b.test.ts").write_text(bad)
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "c.ts").write_text(bad)
    (tmp_path / "ok.ts").write_text("export const a = 1;\n")
    assert check_path(tmp_path) == []


def test_directory_is_walked_and_files_are_named(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "x.ts").write_text("if (!a) {}\n")
    [finding] = check_path(tmp_path)
    assert finding.path.name == "x.ts"


def test_command_line_exit_codes(tmp_path, scripts_dir):
    script = scripts_dir.parent / "readable-code" / "scripts" / "check_readable.py"
    clean = tmp_path / "clean.ts"
    clean.write_text("export const a = 1;\n")
    dirty = tmp_path / "dirty.ts"
    dirty.write_text("if (!a) {}\n")
    ok = subprocess.run([sys.executable, str(script), str(clean)], capture_output=True, text=True)
    bad = subprocess.run([sys.executable, str(script), str(dirty)], capture_output=True, text=True)
    assert ok.returncode == 0 and ok.stdout == ""
    assert bad.returncode == 1 and "dirty.ts:1:" in bad.stdout and "not" in bad.stdout
