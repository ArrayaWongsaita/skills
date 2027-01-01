#!/usr/bin/env python3
"""How often does `for` print the line that a task needs, and how much is there to read? No model: the questions are in lockbox/questions.json.

    search.py [<wiki.py>] [NAME=<number>]...        a number of the script can be set, such as SHOWN_WORDS=800

"agents": what agents asked in runs of this bench, up to three for each line. "written": 72 lines of the big wiki; a model wrote a task
for each, and then, without seeing the line, the question. "messages": the same lines, but the task is what somebody at work would say,
with who wants it and never with a hint at the line; Haiku wrote the question with only the block in front of it. The wiki of the bench
has 20 pages, and more.txt has 73 on other parts of the same program. "named": also counted when only the page of the line is there. The table is for comparing two versions of the script.
"""
import contextlib
import importlib.util
import io
import json
import os
import random
import sys
import tempfile
from pathlib import Path

from bench import HERE, unpack


def main() -> None:
    script = Path(next((arg for arg in sys.argv[1:] if "=" not in arg), HERE.parents[1] / "template" / "wiki.py")).resolve()
    spec = importlib.util.spec_from_file_location("wiki", script)
    wiki = importlib.util.module_from_spec(spec)
    sys.modules["wiki"] = wiki
    spec.loader.exec_module(wiki)
    for name, _, value in (arg.partition("=") for arg in sys.argv[1:] if "=" in arg):
        assert hasattr(wiki, name), f"{script} has no {name}"
        setattr(wiki, name, type(getattr(wiki, name))(value))
    questions = json.loads((HERE / "lockbox" / "questions.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder).resolve()
        for name in ("project", "wiki", "more"):
            unpack(name, project)
        os.chdir(project)
        texts = {path: path.read_text(encoding="utf-8") for path in sorted((project / "wiki").glob("*.md"))}
        later = [path for path in texts if f"=== wiki/{path.name}\n" in (HERE / "lockbox" / "more.txt").read_text(encoding="utf-8")]
        random.Random(1).shuffle(later)
        for asked_by, more in (("agents", 0), ("agents", 25), ("agents", len(later)), ("written", len(later)),
                               ("messages", len(later))):
            for number, path in enumerate(later):
                path.write_text(texts[path], encoding="utf-8") if number < more else path.unlink(missing_ok=True)
            printed = named = words = 0
            for question in questions[asked_by]:
                page = next(path for path, text in texts.items() if question["needs"] in text)
                answer = io.StringIO()
                with contextlib.redirect_stdout(answer):
                    wiki.tell(project / "wiki", question["asked"])
                printed += question["needs"] in answer.getvalue()
                named += f"wiki/{page.name}" in answer.getvalue()
                words += len(answer.getvalue().split())
            count = len(questions[asked_by])
            print(f"{asked_by:8} {len(texts) - len(later) + more:3} pages: printed {printed / count:4.0%}, named {named / count:4.0%} of {count}, {words / count:4.0f} words")


if __name__ == "__main__":
    main()
