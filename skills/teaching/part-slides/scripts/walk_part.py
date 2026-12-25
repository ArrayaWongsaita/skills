#!/usr/bin/env python3
"""Type a Part's shell commands in the order its slides run, and compare what they print with the output on the slides.

    walk_part.py --url <preview url> --part N [--setup FILE] [--skip SLIDE_ID ...] [--timeout 50]
    walk_part.py --html <saved check page> [the same options]

A learner types one slide after the other, so a missing `cd`, an edit no slide shows, or a command left out breaks every later
slide. Building the Part and running each listing alone does not show that. This reads the check page (with headless Chrome),
takes each shell box and each `command` of an Output slide in slide order, and runs them in one bash in a new, empty home folder.
The shell has a terminal, because some programs print less when they are piped (`git log` leaves out `(HEAD -> main)`).

THE COMMANDS REALLY RUN, as you: use it on a Part whose commands you know. HOME is a temporary folder and git may use no remote
except a folder on disk, but a command that names another path or another program reaches it.

Hashes, dates and times are not compared, and the temporary home shows as `~`. An output that is an excerpt passes when its lines
come in the same order. It prints one line per slide: `ok`, `differs` with the lines that differ, `not run` (code in another
language: the learner puts it in a file, so give that file in --setup), or `not reached` (the shell ended or the time ran out).
--setup is a bash file run first, for what earlier Parts left behind. --skip leaves out a slide that shows again a command an
earlier slide already ran. Exit 0 when nothing differs, 1 when something does, 2 when it could not run.
"""
import argparse
import difflib
import fcntl
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
from html.parser import HTMLParser
from pathlib import Path

SHELLS = {"bash", "sh", "shell", "zsh", "console"}
VOID = {"br", "img", "input", "hr", "meta", "link", "source", "wbr", "col"}
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
CHANGING = (
    (re.compile(r"\b[A-Z][a-z]{2} [A-Z][a-z]{2} +\d{1,2} \d\d:\d\d:\d\d \d{4}(?: [+-]\d{4})?"), "<date>"),
    (re.compile(r"\b\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d)?(?:\.\d+)?(?: ?[+-]\d\d:?\d\d|Z)?)?"), "<date>"),
    (re.compile(r"\b\d\d:\d\d(?::\d\d)?\b"), "<time>"),
    (re.compile(r"(?<![\w-])(?=[a-f]*\d)[0-9a-f]{7,40}(?![\w-])"), "<hash>"),
)
CHROMES = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium")


class WalkError(Exception):
    pass


class CheckPageReader(HTMLParser):
    """The desktop slides of a check page, in order: [{id, boxes: [{kind: code|command|output, lang, text}]}]."""

    def __init__(self) -> None:
        super().__init__()
        self.slides: list[dict] = []
        self.done = False
        self._stack: list[tuple[str, str]] = []  # tag, and what leaving it ends
        self._desktop = False
        self._box: dict | None = None
        self._rows = False  # the open box has numbered rows: only the text of `.rs-src` is code
        self._in_source = False
        self._illustrative = False

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        data = dict(attrs)
        classes = (data.get("class") or "").split()
        ends = ""
        if data.get("data-done") == "true":
            self.done = True
        if data.get("data-frame"):
            self._desktop = data["data-frame"] == "desktop"
        elif self._desktop and data.get("data-check-slide"):
            self.slides.append({"id": data["data-check-slide"], "boxes": []})
        elif self._desktop and self.slides:
            inside = [name for _, name in self._stack]
            if tag == "figure":
                self._illustrative = False
                ends = "output-figure" if "rs-output" in classes else "figure"
            elif tag == "figcaption":
                self._illustrative = True  # only an illustrative output has a caption
            elif "rs-command" in classes:
                ends = "command-row"
            elif tag == "pre" or (tag == "code" and "command-row" in inside):
                kind = "code" if "rs-code" in classes else "output" if tag == "pre" else "command"
                if kind == "output" and self._illustrative:
                    kind = "illustrative"
                self._box = {"kind": kind, "lang": data.get("data-lang") or ("bash" if kind == "command" else "text"), "text": ""}
                self._rows = False
                ends = "box"
            elif self._box is not None and "rs-row" in classes:
                self._rows = True
                ends = "row"
            elif self._box is not None and "rs-src" in classes:
                self._in_source = True
                ends = "source"
            elif self._box is not None and "rs-gap" in classes:
                self._rows = True
        self._stack.append((tag, ends))

    def handle_endtag(self, tag):
        while self._stack:
            open_tag, ends = self._stack.pop()
            if ends == "row" and self._box is not None:
                self._box["text"] += "\n"
            elif ends == "source":
                self._in_source = False
            elif ends == "box" and self._box is not None:
                self.slides[-1]["boxes"].append(self._box)
                self._box = None
            if open_tag == tag:
                return

    def handle_data(self, data):
        if self._box is not None and (self._in_source or not self._rows):
            self._box["text"] += data


def read_slides(html: str) -> list[dict]:
    reader = CheckPageReader()
    reader.feed(html)
    if not reader.done or not reader.slides:
        raise WalkError("this is not a finished check page (no data-done=\"true\", or no slide)")
    return reader.slides


def steps_of(slides: list[dict], skip: set[str]) -> list[dict]:
    """One step per code box: {slide, lang, code, expected}. An output belongs to the box before it on the same slide."""
    unknown = skip - {slide["id"] for slide in slides}
    if unknown:
        raise WalkError(f"--skip names no slide of this Part: {', '.join(sorted(unknown))}")
    steps: list[dict] = []
    for slide in slides:
        if slide["id"] in skip:
            continue
        mine: dict | None = None
        for box in slide["boxes"]:
            if box["kind"] in ("code", "command"):
                code = "\n".join(re.sub(r"^\$ ", "", line) for line in box["text"].rstrip("\n").split("\n"))
                mine = {"slide": slide["id"], "lang": box["lang"].lower(), "code": code, "expected": None}
                steps.append(mine)
            elif box["kind"] == "output" and mine is not None and mine["expected"] is None:
                mine["expected"] = box["text"]
    return steps


def normalise(text: str, homes: tuple[str, ...] = ()) -> list[str]:
    text = ANSI.sub("", text).replace("\r\n", "\n")
    for home in sorted(homes, key=len, reverse=True):
        text = text.replace(home, "~")
    lines = []
    for line in text.split("\n"):
        line = next((part for part in reversed(line.split("\r")) if part.strip()), "")  # a progress line shows its last state
        for pattern, name in CHANGING:
            line = pattern.sub(name, line)
        lines.append(line.rstrip())
    while lines and not lines[-1]:
        lines.pop()
    while lines and not lines[0]:
        lines.pop(0)
    return lines


def shows(expected: list[str], actual: list[str]) -> bool:
    """True when the slide's lines come in this order in what was printed: the whole output, or an excerpt of it."""
    rest = iter(actual)
    return all(line in rest for line in expected)


def run_steps(codes: list[str], setup: str | None, timeout: float) -> tuple[list[str | None], tuple[str, ...]]:
    """What each code printed, run one after the other in one shell on a terminal; None for one the shell did not finish."""
    root = Path(tempfile.mkdtemp(prefix="walk-part-"))
    home = root / "home"
    home.mkdir()
    mark = f"@@walk-{os.getpid()}"
    lines = ['cd "$HOME"']
    if setup is not None:
        (root / "setup.sh").write_text(setup, encoding="utf-8")
        lines.append(f". '{root}/setup.sh' </dev/null >/dev/null 2>&1")
    for i, code in enumerate(codes):
        (root / f"{i}.sh").write_text(code + "\n", encoding="utf-8")
        lines += [f"printf '\\n{mark}-start-{i}@@\\n'", f". '{root}/{i}.sh' </dev/null", f"printf '\\n{mark}-end-{i}@@\\n'"]
    (root / "walk.sh").write_text("\n".join(lines) + "\n", encoding="utf-8")
    env = {
        "HOME": str(home), "PATH": os.environ.get("PATH", os.defpath), "LANG": os.environ.get("LANG", "en_US.UTF-8"), "TERM": "dumb",
        "PAGER": "cat", "GIT_PAGER": "cat", "EDITOR": "true", "GIT_EDITOR": "true", "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_ALLOW_PROTOCOL": "file", "GIT_SSH_COMMAND": "/usr/bin/false", "GIT_TERMINAL_PROMPT": "0",
    }
    leader, follower = pty.openpty()
    try:
        fcntl.ioctl(follower, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
        proc = subprocess.Popen(["bash", "--noprofile", "--norc", str(root / "walk.sh")], cwd=home, env=env,
                                stdin=subprocess.DEVNULL, stdout=follower, stderr=follower, start_new_session=True)
        os.close(follower)
        seen = b""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ready, _, _ = select.select([leader], [], [], 0.1)
            if ready:
                try:
                    chunk = os.read(leader, 65536)
                except OSError:  # Linux: the last process that held the terminal is gone
                    break
                if not chunk:
                    break
                seen += chunk
            elif proc.poll() is not None:
                break
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # what a command left running in the background ends too
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()
    finally:
        os.close(leader)
        shutil.rmtree(root, ignore_errors=True)
    text = seen.decode("utf-8", errors="replace").replace("\r\n", "\n")
    printed: list[str | None] = []
    for i in range(len(codes)):
        found = re.search(rf"{mark}-start-{i}@@\n(.*?)\n?{mark}-end-{i}@@", text, re.S)
        printed.append(found.group(1) if found else None)
    return printed, (str(home), str(home.resolve()))


def walk(slides: list[dict], *, setup: str | None = None, skip: set[str] = frozenset(), timeout: float = 50) -> tuple[list[str], bool]:
    """The report's lines, and whether every output matched."""
    steps = steps_of(slides, set(skip))
    shell = [step for step in steps if step["lang"] in SHELLS]
    printed, homes = run_steps([step["code"] for step in shell], setup, timeout) if shell else ([], ())
    results = {id(step): text for step, text in zip(shell, printed)}
    report: list[str] = []
    good = True
    for step in steps:
        if step["lang"] not in SHELLS:
            report.append(f"not run {step['slide']} ({step['lang']})")
            continue
        text = results[id(step)]
        if text is None:
            good = False
            report.append(f"not reached {step['slide']}: the shell ended or the time ran out at or before this slide")
            continue
        if step["expected"] is None:
            report.append(f"ok {step['slide']} (no output on the slide)")
            continue
        expected, actual = normalise(step["expected"], homes), normalise(text, homes)
        if shows(expected, actual):
            report.append(f"ok {step['slide']}")
            continue
        good = False
        report.append(f"differs {step['slide']}")
        diff = list(difflib.unified_diff(expected, actual, "on the slide", "printed", lineterm="", n=1))
        report.extend(f"    {line}" for line in diff[:40])
    return report, good


def check_page(url: str, part: int, chrome: str | None) -> str:
    browser = chrome or os.environ.get("CHROME") or next((path for path in CHROMES if Path(path).is_file()), None) \
        or next((found for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser") if (found := shutil.which(name))), None)
    if not browser:
        raise WalkError("no Chrome or Chromium found: set CHROME=<path>, or save the check page and pass --html")
    profile = tempfile.mkdtemp(prefix="walk-part-chrome-")
    try:
        result = subprocess.run(
            [browser, "--headless=new", "--use-mock-keychain", "--password-store=basic", "--no-first-run", "--no-default-browser-check",
             f"--user-data-dir={profile}", "--virtual-time-budget=20000", "--dump-dom", f"{url.rstrip('/')}/#/check/part-{part:02d}"],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise WalkError(f"Chrome could not read the check page: {error}") from error
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    return result.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="the address of the course's preview")
    parser.add_argument("--part", type=int)
    parser.add_argument("--html", type=Path, help="a saved check page, instead of --url and --part")
    parser.add_argument("--setup", type=Path, help="a bash file to run first")
    parser.add_argument("--skip", nargs="+", default=[], metavar="SLIDE_ID")
    parser.add_argument("--timeout", type=float, default=50, help="seconds for all the commands together (default: %(default)s)")
    parser.add_argument("--chrome", help="the browser to read the check page with")
    args = parser.parse_args(argv)
    if args.html is None and (args.url is None or args.part is None):
        parser.error("give --url and --part, or --html")
    try:
        html = args.html.read_text(encoding="utf-8") if args.html else check_page(args.url, args.part, args.chrome)
        setup = args.setup.read_text(encoding="utf-8") if args.setup else None
        report, good = walk(read_slides(html), setup=setup, skip=set(args.skip), timeout=args.timeout)
    except (OSError, WalkError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print("\n".join(report) or "no code on the slides")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
