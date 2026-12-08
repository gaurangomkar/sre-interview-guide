# Flashcards

Every difficulty-tagged question in the guide, as CSV files you can import into [Anki](https://docs.ankiweb.net/importing/text-files.html). The cards are generated from the Markdown pages by a script; don't edit the CSV files by hand.

| File | Cards |
|---|---|
| [sre-guide.csv](sre-guide.csv) | all 496 |
| [sre-guide-easy.csv](sre-guide-easy.csv) | 98 `easy` |
| [sre-guide-medium.csv](sre-guide-medium.csv) | 125 `medium` |
| [sre-guide-hard.csv](sre-guide-hard.csv) | 273 `hard` |
| [sre-guide-google.csv](sre-guide-google.csv) | 31 from the [Google pages](../google/README.md) (also in the files above, as `hard` unless tagged otherwise) |

## Import

1. In Anki, choose File > Import and pick a CSV file.
2. The first lines of each file (`#separator:comma`, `#html:true`, `#tags column:3`) tell Anki how to read it. Check the preview shows the question in the first field and the answer in the second.
3. Choose a deck and the "Basic" note type, then import.

Columns are Front (the question), Back (the answer as simple HTML) and Tags. Tags are the tier (`tier1` to `tier4`, `rapid-fire` or `google`), the page name and the difficulty, so you can build a filtered deck such as `tag:hard tag:linux-internals`.

Tier pages, scenario banks and mock scripts have no tags and aren't included. On the Google pages, every numbered question in a Quiz or Self-check section becomes a card. Tables inside answers are shown as preformatted text.

## Regenerate

```bash
python3 tools/tag_questions.py          # give untagged questions their tier's default tag
python3 tools/export_flashcards.py      # rewrite these files
python3 tools/export_flashcards.py --check
```

CI runs both `--check` commands and the tests in `coding/tests/test_tools.py`, so a new question without a tag, or a stale export, fails the build. The default tag for an untagged question is `easy` in tier 1, `medium` in tier 2, and `hard` in tiers 3 and 4; change the tag on the question line by hand if you disagree.
