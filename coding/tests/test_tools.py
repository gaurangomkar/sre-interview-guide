import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import export_flashcards as fc
import tag_questions as tq

PAGE = """# Page

## Self-check questions

1. First question? `medium`

   <details>
   <summary>Answer</summary>

   Use `ls -l` and **read** the output.

   - one
   - two

   </details>

2. Second question?

   <details>
   <summary>Answer</summary>

   Plain answer.

   </details>

## Links

1. Not a question
"""

RAPID = """1. `easy` What is `/etc`?

   <details>
   <summary>Answer</summary>

   Config.

   </details>
"""


QUIZ = """# Page

<details>
<summary>1. Not in a quiz section</summary>

Ignored.

</details>

## Self-check

<details>
<summary>1. Why `fsync`?</summary>

Because **write** only reaches the page cache.

</details>

<details>
<summary>2. An easy one `easy`</summary>

Yes.

</details>

## Sources
"""


class TestTagger(unittest.TestCase):
    def test_tags_only_untagged_questions_in_question_sections(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "page.md"
            p.write_text(PAGE)
            self.assertEqual(tq.process(p, "hard", write=True), 1)
            text = p.read_text()
            self.assertIn("1. First question? `medium`\n", text)
            self.assertIn("2. Second question? `hard`\n", text)
            self.assertIn("1. Not a question\n", text)
            self.assertEqual(tq.process(p, "hard", write=True), 0)

    def test_repo_is_fully_tagged(self):
        for tier in tq.TIER:
            for page in (ROOT / "path" / tier).glob("*.md"):
                self.assertEqual(tq.process(page, "x", write=False), 0, page.name)


class TestFlashcards(unittest.TestCase):
    def test_inline_and_html(self):
        self.assertEqual(
            fc.inline("Use `a<b` & **bold**"),
            "Use <code>a&lt;b</code> &amp; <b>bold</b>",
        )
        out = fc.to_html(["Para one", "", "- a", "- b", "", "```", "x < y", "```"])
        self.assertEqual(
            out, "<p>Para one</p><ul><li>a</li><li>b</li></ul><pre>x &lt; y</pre>"
        )

    def test_cards_from_page(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "page.md"
            p.write_text(PAGE)
            cards = list(fc.cards_in(p, ["tier2", "page"]))
            self.assertEqual(len(cards), 1)
            diff, front, back, tags = cards[0]
            self.assertEqual(diff, "medium")
            self.assertEqual(front, "First question?")
            self.assertEqual(tags, ["tier2", "page", "medium"])
            self.assertIn("<code>ls -l</code>", back)
            self.assertIn("<li>two</li>", back)
            self.assertNotIn("summary", back)

    def test_rapid_fire_prefix_format(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "rf.md"
            p.write_text(RAPID)
            (card,) = fc.cards_in(p, ["rapid-fire"])
            self.assertEqual(card[:2], ("easy", "What is <code>/etc</code>?"))

    def test_summary_quiz_cards(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "quiz.md"
            p.write_text(QUIZ)
            cards = list(fc.summary_cards_in(p, ["google", "quiz"]))
            self.assertEqual(len(cards), 2)
            diff, front, back, tags = cards[0]
            self.assertEqual((diff, front), ("hard", "Why <code>fsync</code>?"))
            self.assertEqual(back, "<p>Because <b>write</b> only reaches the page cache.</p>")
            self.assertEqual(tags, ["google", "quiz", "hard"])
            self.assertEqual(cards[1][:2], ("easy", "An easy one"))

    def test_google_pages_have_cards(self):
        cards = [c for c in fc.collect() if "google" in c[3]]
        self.assertGreaterEqual(len(cards), 30)

    def test_generated_files_are_current(self):
        cards = fc.collect()
        self.assertGreater(len(cards), 400)
        self.assertEqual((fc.OUT / "sre-guide.csv").read_text(), fc.render(cards))


if __name__ == "__main__":
    unittest.main()
