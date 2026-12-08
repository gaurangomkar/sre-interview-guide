"""Parent and child processes: run a command with a timeout, safely.

The traps an interviewer is checking for:
- A timeout that kills only the direct child leaves its children running
  (a shell script's sleep, a server's workers). Start the child in its own
  process group and kill the group.
- Reading stdout only after the child exits can deadlock if the child fills
  the pipe buffer (64 KB on Linux) and blocks. communicate() reads both pipes
  while waiting.
- Not waiting for a child leaves a zombie. subprocess waits for you.
- SIGTERM first, then SIGKILL after a grace period, so the child can clean up.
"""
from __future__ import annotations

import os
import signal
import subprocess


def run_with_timeout(cmd, timeout: float, grace: float = 2.0):
    """Run cmd (a list). Return (returncode, stdout, stderr, timed_out).

    On timeout, send SIGTERM to the whole process group, wait `grace`
    seconds, then SIGKILL it. returncode is negative for death by signal,
    as in subprocess (e.g. -15 for SIGTERM).
    """
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         start_new_session=True, text=True)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out, err, False
    except subprocess.TimeoutExpired:
        _signal_group(p.pid, signal.SIGTERM)
        try:
            out, err = p.communicate(timeout=grace)
        except subprocess.TimeoutExpired:
            _signal_group(p.pid, signal.SIGKILL)
            out, err = p.communicate()
        return p.returncode, out, err, True


def _signal_group(pgid: int, sig: int):
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        pass  # already gone


def run_many(cmds, timeout: float, max_parallel: int = 4):
    """Run several commands, at most max_parallel at a time. Return results in input order."""
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=max_parallel) as pool:
        return list(pool.map(lambda c: run_with_timeout(c, timeout), cmds))
