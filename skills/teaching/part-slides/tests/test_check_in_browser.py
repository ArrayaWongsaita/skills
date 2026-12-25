"""The check page in a real browser, on a Part that is broken on purpose: what jsdom cannot measure (lines, boxes, fonts).

Needs the template's node_modules and Chrome; skipped otherwise.
"""

import functools
import html
import http.server
import re
import shutil
import threading

import pytest

import scaffold
import walk_part
from conftest import TEMPLATE
from test_app_build import HERE, _chrome, _ok, needs_node

pytestmark = [needs_node, pytest.mark.skipif(_chrome() is None, reason="needs Chrome or Chromium (or CHROME=<path>)")]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def page(tmp_path_factory) -> str:
    """The finished check page of tests/fixtures/broken-part.tsx, as HTML."""
    course = tmp_path_factory.mktemp("courses") / "fixture-course"
    scaffold.run(course, title="Fixture", language="en", part=1, slug="broken", part_title="Broken on purpose", skip_install=True)
    web = course / "web"
    (web / "node_modules").symlink_to(TEMPLATE / "node_modules", target_is_directory=True)
    shutil.copy(HERE / "fixtures" / "broken-part.tsx", web / "src/parts/part-01.tsx")
    shutil.copy(HERE / "fixtures" / "broken-part.data.ts", web / "src/parts/part-01.data.ts")
    _ok(["pnpm", "run", "build"], web)  # with tsc: the fixture uses each layout as a course does
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(web / "dist")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        text = walk_part.check_page(f"http://127.0.0.1:{server.server_port}", 1, _chrome())
    finally:
        server.shutdown()
        server.server_close()
    assert 'data-done="true"' in text
    return text


def problems(page: str) -> set[tuple[str, str]]:
    table = re.search(r"<table[^>]*data-findings.*?</table>", page, re.S).group(0)
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", cell)) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)] for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S)]
    return {(row[0], row[2]) for row in rows if len(row) == 5 and row[3] == "problem"}


def test_the_check_page_reports_each_mistake_and_nothing_on_the_slides_that_are_right(page):
    assert problems(page) == {
        ("1-002", "clipped-code"),  # an output longer than its room
        ("1-003", "struck-label"),  # an arrow through a label
        ("1-004", "struck-label"),  # a label wider than its box
        ("1-006", "broken-ref"),  # an answer that revisits its question and names a choice by number
        ("1-007", "broken-ref"),  # no output of that name
        ("1-008", "broken-ref"),  # lines past the end of the listing
        ("1-009", "unknown-hash"),  # a hash from an earlier run
    }  # and none on 1-010 to 1-016: every figure of the template, a label beside an arrow, 15 rows of output under their command


def test_walk_part_reads_the_commands_and_outputs_the_template_really_draws(page):
    steps = {step["slide"]: step for step in walk_part.steps_of(walk_part.read_slides(page), set())}
    assert steps["1-010"] == {"slide": "1-010", "lang": "bash", "code": "git log --oneline", "expected": "4f2a9c1 add the list"}
    assert steps["1-016"]["code"] == "git status" and steps["1-016"]["expected"].startswith("row 1 of the run\nrow 2")
