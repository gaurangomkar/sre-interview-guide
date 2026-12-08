#!/usr/bin/env python3
"""Export every tagged question in the guide as Anki-importable flashcards.

    python3 tools/export_flashcards.py          # write interview/flashcards/
    python3 tools/export_flashcards.py --check  # exit 1 if the files are stale

Writes sre-guide.csv (all cards) and one CSV per difficulty. Columns:
Front, Back (HTML), Tags (space separated: tier, topic, difficulty). The files
start with Anki's import directives, so File > Import picks up the separator,
HTML mode and the tags column by itself.

A card is a numbered question that carries an `easy`, `medium` or `hard` tag
and is followed by a <details> block, either in the path/ pages
("N. Question `tag`") or in interview/rapid-fire-linux.md ("N. `tag` Question").

The Google pages (interview/google/*.md) use a different shape: a <details>
block whose <summary> is the numbered question, under a "Quiz" or
"Self-check" heading. Those cards are tagged `google` and `hard` (they are
interview-level), and also go into sre-guide-google.csv.
"""

import csv
import html
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "interview" / "flashcards"
TAG = r"`(easy|medium|hard)`"
TAIL = re.compile(r"\s*" + TAG + r"\s*$")
HEAD = re.compile(r"^" + TAG + r"\s+")
NUMBERED = re.compile(r"^(\d+)\.\s+(.*)$")
TIERS = {
    "1-beginner": "tier1",
    "2-intermediate": "tier2",
    "3-advanced": "tier3",
    "4-staff": "tier4",
}


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    out = []
    for part in re.split(r"(`[^`]+`)", text):
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append("<code>" + esc(part[1:-1]) + "</code>")
        else:
            part = esc(part)
            part = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", part)
            part = re.sub(r"(?<!\*)\*([^*\s][^*]*)\*(?!\*)", r"<i>\1</i>", part)
            out.append(part)
    return "".join(out)


def to_html(lines: list[str]) -> str:
    out: list[str] = []
    para: list[str] = []
    items: list[str] = []
    kind = ""

    def flush_para():
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
            para.clear()

    def flush_list():
        nonlocal kind
        if items:
            body = "".join(f"<li>{inline(x)}</li>" for x in items)
            out.append(f"<{kind}>{body}</{kind}>")
            items.clear()
        kind = ""

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("```"):
            flush_para()
            flush_list()
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            out.append("<pre>" + esc("\n".join(code)) + "</pre>")
        elif line.startswith("|"):
            flush_para()
            flush_list()
            table = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table.append(lines[i].strip())
                i += 1
            out.append("<pre>" + esc("\n".join(table)) + "</pre>")
            continue
        elif not line:
            flush_para()
            flush_list()
        elif re.match(r"[-*] ", line):
            flush_para()
            if kind not in ("", "ul"):
                flush_list()
            kind = "ul"
            items.append(line[2:])
        elif re.match(r"\d+\. ", line):
            flush_para()
            if kind not in ("", "ol"):
                flush_list()
            kind = "ol"
            items.append(re.sub(r"^\d+\. ", "", line))
        else:
            flush_list()
            para.append(line)
        i += 1
    flush_para()
    flush_list()
    return "".join(out)


def cards_in(path: Path, base_tags: list[str]):
    lines = path.read_text().split("\n")
    for i, line in enumerate(lines):
        m = NUMBERED.match(line)
        if not m:
            continue
        text = m.group(2)
        tail, head = TAIL.search(text), HEAD.match(text)
        if tail:
            diff, text = tail.group(1), TAIL.sub("", text)
        elif head:
            diff, text = head.group(1), HEAD.sub("", text)
        else:
            continue
        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines) or lines[j].strip() != "<details>":
            continue
        k = j + 1
        body = []
        while k < len(lines) and lines[k].strip() != "</details>":
            body.append(lines[k])
            k += 1
        body = [b for b in body if not b.strip().startswith("<summary>")]
        yield diff, inline(text.strip()), to_html(body), [*base_tags, diff]


SUMMARY_Q = re.compile(r"^<summary>(\d+)\.\s+(.*)</summary>$")
QUIZ_HEADINGS = ("## quiz", "## self-check")


def summary_cards_in(path: Path, base_tags: list[str], diff: str = "hard"):
    """Cards from <details><summary>N. Question</summary>answer</details>
    blocks under a Quiz or Self-check heading."""
    lines = path.read_text().split("\n")
    in_quiz = False
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("## "):
            in_quiz = line.lower().startswith(QUIZ_HEADINGS)
        m = SUMMARY_Q.match(line) if in_quiz else None
        if m and i > 0 and lines[i - 1].strip() == "<details>":
            text = m.group(2)
            tail = TAIL.search(text)
            d = tail.group(1) if tail else diff
            text = TAIL.sub("", text)
            k = i + 1
            body = []
            while k < len(lines) and lines[k].strip() != "</details>":
                body.append(lines[k])
                k += 1
            yield d, inline(text.strip()), to_html(body), [*base_tags, d]
            i = k
        i += 1


def collect():
    cards = []
    for tier_dir, tier in TIERS.items():
        for page in sorted((ROOT / "path" / tier_dir).glob("*.md")):
            cards.extend(cards_in(page, [tier, page.stem]))
    rapid = ROOT / "interview" / "rapid-fire-linux.md"
    cards.extend(cards_in(rapid, ["rapid-fire", rapid.stem]))
    for page in sorted((ROOT / "interview" / "google").glob("*.md")):
        cards.extend(summary_cards_in(page, ["google", page.stem]))
    return cards


def render(cards) -> str:
    buf = io.StringIO()
    buf.write("#separator:comma\n#html:true\n#tags column:3\n")
    w = csv.writer(buf, lineterminator="\n", quoting=csv.QUOTE_ALL)
    for _, front, back, tags in cards:
        w.writerow([front, back, " ".join(tags)])
    return buf.getvalue()


def main() -> int:
    cards = collect()
    files = {"sre-guide.csv": render(cards)}
    for d in ("easy", "medium", "hard"):
        files[f"sre-guide-{d}.csv"] = render([c for c in cards if c[0] == d])
    files["sre-guide-google.csv"] = render([c for c in cards if "google" in c[3]])
    if "--check" in sys.argv:
        stale = [
            n
            for n, t in files.items()
            if not (OUT / n).exists() or (OUT / n).read_text() != t
        ]
        print(
            "stale: " + ", ".join(stale)
            if stale
            else f"up to date ({len(cards)} cards)"
        )
        return 1 if stale else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for n, t in files.items():
        (OUT / n).write_text(t)
    counts = {d: sum(1 for c in cards if c[0] == d) for d in ("easy", "medium", "hard")}
    google = sum(1 for c in cards if "google" in c[3])
    print(f"{len(cards)} cards {counts}, {google} from the Google pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
