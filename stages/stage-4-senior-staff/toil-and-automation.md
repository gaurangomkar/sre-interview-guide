# Toil and automation

## What to understand

- The SRE book defines toil as work that is manual, repetitive, automatable, tactical, has no enduring value, and grows linearly with the service. Not all ops work is toil; incident response and design work aren't.
- Google's stated aim is to keep toil under 50% of an SRE's time. Whatever your number, **measure it**: track tickets, pages and manual tasks for a few weeks and sort by time spent.
- What to automate first: high frequency × time per occurrence × risk of human error. A weekly one-hour task with a scary manual step beats a daily two-minute one.
- Automation has its own cost: it needs tests, owners and monitoring. Badly built automation fails faster and wider than a person would.
- Ladder of automation: documented runbook → script a human runs → script with a button → fully automatic with guardrails → the problem designed away.
- Alert noise is toil too. Delete or downgrade alerts that never lead to action.

## Lab

List every manual task you did during the Stage 2 game day and the following week. Pick one and automate it, with a dry-run mode and a log of what it did.

## Self-check questions

1. Is answering a page toil? Is writing a postmortem?
2. How would you measure toil on a team?
3. Give an example where automation made an outage worse.

## Links

- [SRE book: eliminating toil](https://sre.google/sre-book/eliminating-toil/).
- [SRE Workbook: eliminating toil](https://sre.google/workbook/eliminating-toil/).
