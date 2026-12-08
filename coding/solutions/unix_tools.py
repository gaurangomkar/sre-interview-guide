"""Small versions of Unix tools, the kind Google SRE-SE coding rounds ask for.

- du(path): disk usage per directory, like `du -s` with hard links counted once
- find(path, ...): name glob, type, minimum size and maximum age
- ps(proc_root): processes from /proc (or a fake /proc for tests)
- tail_follow(path): `tail -F`, surviving log rotation

Each one is the "level 1" answer. The follow-ups are in interview/google/coding.md.
"""
from __future__ import annotations

import fnmatch
import os
import stat
import time


def du(path: str) -> dict:
    """Return {directory: bytes used by it and everything under it}.

    Counts allocated blocks (st_blocks * 512), like du, not apparent size.
    Doesn't follow symlinks. A file with several hard links is counted once.
    Unreadable directories are skipped and listed in the "errors" key.
    """
    seen = set()
    totals = {}
    errors = []

    def onerror(err):
        errors.append(err.filename)

    # topdown=False visits children before parents, so a parent can add up
    # its children's totals.
    for dirpath, dirnames, filenames in os.walk(path, topdown=False, onerror=onerror):
        size = 0
        try:
            st = os.lstat(dirpath)
            size += st.st_blocks * 512
        except OSError:
            errors.append(dirpath)
        for name in filenames:
            full = os.path.join(dirpath, name)
            try:
                st = os.lstat(full)
            except OSError:
                errors.append(full)
                continue
            key = (st.st_dev, st.st_ino)
            if st.st_nlink > 1:
                if key in seen:
                    continue
                seen.add(key)
            size += st.st_blocks * 512
        for name in dirnames:
            child = os.path.join(dirpath, name)
            # os.walk lists symlinks to directories in dirnames but doesn't
            # descend into them; count the link itself.
            if os.path.islink(child):
                try:
                    size += os.lstat(child).st_blocks * 512
                except OSError:
                    pass
                continue
            size += totals.get(child, 0)
        totals[dirpath] = size
    totals["errors"] = errors
    return totals


def find(path: str, name: str | None = None, ftype: str | None = None,
         min_size: int | None = None, max_age_s: float | None = None, now: float | None = None):
    """Yield paths under `path` (including `path` itself) that match every given condition.

    ftype is "f" (regular file), "d" (directory) or "l" (symlink).
    max_age_s keeps entries modified within that many seconds of `now`.
    Output is sorted within each directory so it's stable for tests.
    """
    now = time.time() if now is None else now

    def matches(full):
        try:
            st = os.lstat(full)
        except OSError:
            return False  # vanished or unreadable: skip, like find does after warning
        if name is not None and not fnmatch.fnmatch(os.path.basename(full), name):
            return False
        if ftype is not None:
            if stat.S_ISLNK(st.st_mode):
                kind = "l"
            elif stat.S_ISDIR(st.st_mode):
                kind = "d"
            elif stat.S_ISREG(st.st_mode):
                kind = "f"
            else:
                kind = "?"
            if kind != ftype:
                return False
        if min_size is not None and st.st_size < min_size:
            return False
        return max_age_s is None or now - st.st_mtime <= max_age_s

    root = path.rstrip("/") or "/"
    if matches(root):
        yield root
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for entry in sorted(dirnames + filenames):
            full = os.path.join(dirpath, entry)
            if matches(full):
                yield full


def ps(proc_root: str = "/proc"):
    """Return a list of dicts: pid, ppid, state, threads, rss_kb, comm, cmdline.

    Reads /proc/<pid>/stat for state and ppid, /proc/<pid>/status for threads
    and RSS, and /proc/<pid>/cmdline. Processes that exit while we read them
    are skipped, which is the race every real ps has to handle.
    """
    procs = []
    for entry in os.listdir(proc_root):
        if not entry.isdigit():
            continue
        base = os.path.join(proc_root, entry)
        try:
            with open(os.path.join(base, "stat")) as f:
                raw = f.read()
            # comm is in parentheses and may contain spaces or ")"; split on the last ")".
            comm = raw[raw.index("(") + 1:raw.rindex(")")]
            fields = raw[raw.rindex(")") + 2:].split()
            state, ppid = fields[0], int(fields[1])
            threads, rss_kb = 1, 0
            with open(os.path.join(base, "status")) as f:
                for line in f:
                    if line.startswith("Threads:"):
                        threads = int(line.split()[1])
                    elif line.startswith("VmRSS:"):
                        rss_kb = int(line.split()[1])
            with open(os.path.join(base, "cmdline"), "rb") as f:
                cmdline = f.read().replace(b"\0", b" ").decode(errors="replace").strip()
        except (FileNotFoundError, ProcessLookupError, ValueError, IndexError):
            continue
        procs.append({"pid": int(entry), "ppid": ppid, "state": state, "threads": threads,
                      "rss_kb": rss_kb, "comm": comm, "cmdline": cmdline or f"[{comm}]"})
    procs.sort(key=lambda p: p["pid"])
    return procs


def tail_follow(path: str, poll: float = 0.2, stop=None, sleep=time.sleep, from_start: bool = False):
    """Yield lines appended to `path`, like `tail -F`.

    Starts at the end of the file unless from_start is True. Survives rotation:
    if the file is replaced (a new inode), it finishes the old one and reads
    the new one from the start; if it's truncated (size goes down), it rewinds.
    A missing file is waited for. `stop` is a callable checked on every idle
    poll; return True to finish (the tests use it).
    """
    f = None
    ino = None
    partial = ""
    first_open = True
    while True:
        if f is None:
            try:
                f = open(path)  # noqa: SIM115 - held open across yields, closed on stop or rotation
                ino = os.fstat(f.fileno()).st_ino
                if first_open and not from_start:
                    f.seek(0, os.SEEK_END)
                first_open = False
            except FileNotFoundError:
                f = None
        if f is not None:
            chunk = f.read()
            if chunk:
                partial += chunk
                *lines, partial = partial.split("\n")
                yield from lines
                continue
            # Nothing new. Has the file been replaced or truncated?
            try:
                st = os.stat(path)
            except FileNotFoundError:
                st = None
            if st is not None and st.st_ino != ino:
                f.close()
                f = None  # reopen the new file, from the start
                continue
            if st is not None and st.st_size < f.tell():
                f.seek(0)
                continue
        if stop is not None and stop():
            if partial:
                yield partial
            if f is not None:
                f.close()
            return
        sleep(poll)
