# Chaos engineering and game days

## What to understand

- Chaos engineering is running **experiments**, not breaking things for fun. Each experiment has:
  - a steady-state hypothesis ("checkout SLI stays above 99.9% if one zone loses its database replica"),
  - a small blast radius to start with,
  - an abort condition and a tested rollback,
  - someone watching.
- **Game days** are rehearsed incidents with people: practise the response, the comms, the runbooks.
- Start in staging, move to production only when the system and the team are ready, and get agreement from the teams affected.
- Common experiments: kill an instance, kill a zone's worth of instances, add latency to a dependency, fill a disk, expire a certificate, fail over the database.
- Some teams use STPA (system-theoretic process analysis) to find hazards in control loops before they become incidents; worth knowing exists if you're going for staff roles.

## Lab

Design and run one experiment against your local setup: inject 500 ms of latency on the database calls (with `tc netem` or a proxy like Toxiproxy). Write the hypothesis, the abort condition, what you saw, and what you changed.

## Self-check questions

1. What makes a chaos experiment safe to run in production?
2. Game day vs chaos experiment?
3. What would you test first on a new service, and why?

## Links

- [Principles of Chaos Engineering](https://principlesofchaos.org/).
- [SRE book: testing for reliability](https://sre.google/sre-book/testing-reliability/).
