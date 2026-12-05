# Contributing

Corrections, interview reports and better links are all welcome. Open an issue or a pull request.

## Interview reports

The company pages are only as good as their sources. If you've interviewed somewhere:

- Add what you remember about the rounds: order, length, format, topics. Leave out anything under NDA and don't paste exact questions that you agreed not to share.
- Say the role title, level, location and month/year.
- If you've written it up publicly (blog, Reddit, Blind, Jointaro, Glassdoor), link it. If you haven't, say "first-hand, unpublished" in the PR description; I may ask a couple of questions before merging.
- Update the page's **Last checked** date and, if your report changes how solid the evidence is, the **Evidence** grade (definitions are in [companies/README.md](companies/README.md)).

## Rules for sources

- Every claim about a company needs a source a reader can open, or a clear note that it's unlinked (some LinkedIn posts have no stable URL).
- Mark reconstructions and aggregator summaries as such.
- Don't invent rounds to fill a gap. "Unknown" is a fine answer.
- No copying text from other repos or paywalled posts. Summarise in your own words and link.
- Only put words in quotation marks if you've read them in the original. If you could only see a post or comment through search results, say so.
- Add new sources to [SOURCES.md](SOURCES.md) with a status (verified, via search, not re-checked or unverified).
- New pages go in the tier they belong to under [path/](path/README.md); update that tier's README and the [progress checklist](progress-checklist.md).

## Style

- Write plainly, like you're explaining it to a colleague. Short sentences, no hype.
- Prefer tables and lists for loops and checklists, prose for explanations.
- Use relative links between pages.

## Checks

Pull requests run markdownlint and a link checker (see `.github/workflows/docs.yml`). To run them locally:

```bash
npx markdownlint-cli2 "**/*.md"
lychee --config lychee.toml .
```

Some sites (Glassdoor, Jointaro, Blind, LeetCode, LinkedIn, Reddit, X, DevOps Network and a few others) block automated link checks, so they're excluded in `lychee.toml`. Check those by hand when you add or change them.
