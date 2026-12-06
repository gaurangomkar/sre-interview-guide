#!/usr/bin/env python3
"""Add a difficulty tag to numbered questions in path/ pages that don't have one.

Default tag by tier: 1-beginner -> easy, 2-intermediate -> medium,
3-advanced and 4-staff -> hard. Questions that already carry a tag are left
alone, so hand-set tags win and the script can be re-run safely.

    python3 tools/tag_questions.py          # rewrite files
    python3 tools/tag_questions.py --check  # exit 1 if any question is untagged
"""

import re
import sys
from pathlib import Path

TIER = {
    "1-beginner": "easy",
    "2-intermediate": "medium",
    "3-advanced": "hard",
    "4-staff": "hard",
}
QUESTION_SECTION = re.compile(r"^## (Interview questions|Self-check questions)\s*$")
NUMBERED = re.compile(r"^\d+\.\s")
TAGGED = re.compile(r"`(easy|medium|hard)`\s*$")


def process(path: Path, tag: str, write: bool) -> int:
    lines = path.read_text().split("\n")
    in_section = False
    changed = 0
    for i, line in enumerate(lines):
        if line.startswith("## "):
            in_section = bool(QUESTION_SECTION.match(line))
            continue
        if not (in_section and NUMBERED.match(line)):
            continue
        following = "\n".join(lines[i + 1 : i + 4])
        if "<details>" not in following or TAGGED.search(line):
            continue
        lines[i] = f"{line.rstrip()} `{tag}`"
        changed += 1
    if changed and write:
        path.write_text("\n".join(lines))
    return changed


def main() -> int:
    check = "--check" in sys.argv
    root = Path(__file__).resolve().parent.parent
    total = 0
    for tier, tag in TIER.items():
        for page in sorted((root / "path" / tier).glob("*.md")):
            n = process(page, tag, write=not check)
            if n:
                print(f"{n:3d} {page.relative_to(root)} -> {tag}")
            total += n
    print(f"{total} question(s) {'untagged' if check else 'tagged'}")
    return 1 if check and total else 0


if __name__ == "__main__":
    sys.exit(main())
