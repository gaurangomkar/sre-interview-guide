"""Convert human-readable sizes to bytes and back.

    parse_size("1.5K")      -> 1536      (binary by default, like ls -h and du -h)
    parse_size("1.5kB")     -> 1500      (an explicit "B" after the prefix means SI)
    parse_size("2 MiB")     -> 2097152
    format_size(1536)       -> "1.5K"

The interview point is the ambiguity: does "K" mean 1000 or 1024? Ask. Here
a bare prefix (K, M, G) or an "iB" suffix means powers of 1024, and a prefix
followed by "B" (kB, MB, GB) means powers of 1000. Change BARE_IS_BINARY if
the interviewer wants the other convention.
"""
from __future__ import annotations

import re

PREFIXES = "KMGTPE"
BARE_IS_BINARY = True

_SIZE = re.compile(r"^\s*(?P<num>\d+(?:\.\d+)?)\s*(?P<prefix>[kKMGTPE]?)(?P<suffix>i?B?)\s*$")


def parse_size(text: str) -> int:
    """Return the number of bytes in a size string. Raise ValueError if it isn't one."""
    m = _SIZE.match(text)
    if not m:
        raise ValueError(f"not a size: {text!r}")
    num, prefix, suffix = m.group("num"), m.group("prefix").upper(), m.group("suffix")
    if not prefix:
        if suffix not in ("", "B"):
            raise ValueError(f"not a size: {text!r}")
        if "." in num:
            raise ValueError(f"fractional bytes: {text!r}")
        return int(num)
    if suffix == "iB":
        base = 1024
    elif suffix == "B":
        base = 1000
    elif suffix == "":
        base = 1024 if BARE_IS_BINARY else 1000
    else:  # "i" alone
        raise ValueError(f"not a size: {text!r}")
    power = PREFIXES.index(prefix) + 1
    # Decimal arithmetic on the digits avoids float rounding for values like 0.1K.
    whole, _, frac = num.partition(".")
    scale = base ** power
    value = int(whole) * scale
    if frac:
        value += int(frac) * scale // (10 ** len(frac))
    return value


def format_size(n: int, base: int = 1024) -> str:
    """Format bytes the way `ls -h` does: one decimal below 10, none above."""
    if n < 0:
        raise ValueError("negative size")
    if n < base:
        return f"{n}"
    value = float(n)
    for prefix in PREFIXES:
        value /= base
        if value < base or prefix == PREFIXES[-1]:
            if value < 10:
                return f"{value:.1f}".rstrip("0").rstrip(".") + prefix
            return f"{value:.0f}{prefix}"
    raise AssertionError("unreachable")


def total(lines) -> int:
    """Sum a column of sizes, skipping blank lines. Raises on the first bad one, with its line number."""
    sum_ = 0
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            sum_ += parse_size(line)
        except ValueError as e:
            raise ValueError(f"line {i}: {e}") from None
    return sum_
