# Toil and automation

## What to understand

- The SRE book defines toil as work that is manual, repetitive, automatable, tactical, has no enduring value, and grows linearly with the service. Not all ops work is toil; incident response and design work aren't.
- Google's stated aim is to keep toil under 50% of an SRE's time. Whatever your number, **measure it**: track tickets, pages and manual tasks for a few weeks and sort by time spent.
- What to automate first: high frequency × time per occurrence × risk of human error. A weekly one-hour task with a scary manual step beats a daily two-minute one.
- Automation has its own cost: it needs tests, owners and monitoring. Badly built automation fails faster and wider than a person would.
- Ladder of automation: documented runbook → script a human runs → script with a button → fully automatic with guardrails → the problem designed away.
- Alert noise is toil too. Delete or downgrade alerts that never lead to action.

## Lab

List every manual task you did during the intermediate-tier game day and the following week. Pick one and automate it, with a dry-run mode and a log of what it did.

## Self-check questions

1. Is answering a page toil? Is writing a postmortem? `hard`

   <details>
   <summary>Answer</summary>

   The Google SRE book's [chapter on toil](https://sre.google/sre-book/eliminating-toil/) lists "handling pager alerts" as an example of tactical, interrupt-driven toil. In practice, the same page again and again with no lasting fix is clearly toil. A novel incident that leads to real fixes is closer to engineering, though it still counts against on-call load. Writing a postmortem isn't toil: it takes judgement and produces lasting value. Doing it as a box-ticking exercise wastes the value it should have.

   </details>

2. How would you measure toil on a team? `hard`

   <details>
   <summary>Answer</summary>

   Ask people to log time on interrupt work for a few weeks, or sample it (a quick weekly survey of percentage of time on toil), and pull data from tickets and pages: count by type, time to handle, and how often each type recurs. The SRE book suggests keeping toil under 50% of an SRE's time. Use the breakdown to pick what to automate first: frequent, predictable and time-consuming tasks.

   </details>

3. Give an example where automation made an outage worse. `hard`

   <details>
   <summary>Answer</summary>

   AWS's S3 outage in February 2017: a command to remove a small number of servers had a typo and removed far more, taking out subsystems S3 needed. AWS's fix included making the tool remove capacity more slowly and refuse to go below a minimum. See the [AWS summary](https://aws.amazon.com/message/41926/) and [postmortems to study](../3-advanced/postmortems-to-study.md). Automation runs fast and at scale, so it needs rate limits and safety checks that a careful human would apply.

   </details>

## Links

- [SRE book: eliminating toil](https://sre.google/sre-book/eliminating-toil/).
- [SRE Workbook: eliminating toil](https://sre.google/workbook/eliminating-toil/).
