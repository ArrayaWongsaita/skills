#!/usr/bin/env python3
"""Report code in .ts files that the readable-code skill replaces with words.

    check_readable.py <file-or-folder>...

Prints `path:line: code message` per finding and exits 1 when there is any. It reports; it never rewrites. It reads
lines, not syntax, so check a finding before acting on it. Skipped: *.spec.ts, *.test.ts, node_modules, and files
ending .predicate.ts (they define the words).
"""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

QUOTED = re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`""")
NOT_SIGN = re.compile(r"(?<![!=<>])!(?!=)")
NULL_COMPARE = re.compile(r"(?:[!=]==?\s*(?:null|undefined)\b)|(?:\b(?:null|undefined)\s*[!=]==?)")
TERNARY = re.compile(r"\s\?\s.*\s:\s")
SKIPPED_SUFFIXES = (".spec.ts", ".test.ts", ".predicate.ts")

MESSAGES = {
    "not": "write a named predicate such as isMissing(x), or name the opposite condition as a word, instead of '!'",
    "null-compare": "write isMissing(x) or isPresent(x) instead of comparing with null or undefined",
    "ternary": "write an if with named branches instead of a ternary",
    "comment": "rename or extract so the code needs no comment",
}


@dataclass(frozen=True)
class Finding:
    path: Path | None
    line: int
    code: str
    message: str


def check_text(text: str, path: Path | None = None) -> list[Finding]:
    found = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = QUOTED.sub('""', raw)
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")) or "//" in line or "/*" in line:
            codes = ["comment"]
        else:
            codes = [
                code
                for code, pattern in (("not", NOT_SIGN), ("null-compare", NULL_COMPARE), ("ternary", TERNARY))
                if pattern.search(line)
            ]
        found += [Finding(path, number, code, MESSAGES[code]) for code in codes]
    return found


def check_path(path: Path) -> list[Finding]:
    if path.is_dir():
        files = sorted(p for p in path.rglob("*.ts") if "node_modules" not in p.parts)
    else:
        files = [path]
    found = []
    for file in files:
        if file.name.endswith(SKIPPED_SUFFIXES):
            continue
        found += check_text(file.read_text(encoding="utf-8"), file)
    return found


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    findings = [finding for arg in argv[1:] for finding in check_path(Path(arg))]
    for finding in findings:
        print(f"{finding.path}:{finding.line}: {finding.code} {finding.message}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
