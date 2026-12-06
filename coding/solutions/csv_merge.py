"""Merge two CSV files on a key column.

Rules (an example spec, the kind interviewers give):
- rows are matched on `key`
- for a column present in both, the value from `right` wins unless it's empty
- rows only in one file are kept
- conflicts (both non-empty and different) are reported
- output is sorted by a computed field, here `total` descending, then key
"""
import csv
import io


def read_rows(text, key):
    rows = {}
    for row in csv.DictReader(io.StringIO(text)):
        k = row.get(key)
        if not k:
            continue              # skip rows with no key rather than crash
        rows[k] = row
    return rows


def merge(left_text, right_text, key="id"):
    left = read_rows(left_text, key)
    right = read_rows(right_text, key)
    merged, conflicts = {}, []
    for k in left.keys() | right.keys():
        a, b = left.get(k, {}), right.get(k, {})
        row = dict(a)
        for col, val in b.items():
            old = a.get(col, "")
            if val == "":
                continue
            if old not in ("", val):
                conflicts.append((k, col, old, val))
            row[col] = val
        merged[k] = row
    return merged, sorted(conflicts)


def total(row):
    try:
        return float(row.get("qty") or 0) * float(row.get("price") or 0)
    except ValueError:
        return 0.0


def to_csv(merged, key="id"):
    cols = [key] + sorted({c for r in merged.values() for c in r} - {key}) + ["total"]
    rows = sorted(merged.values(), key=lambda r: (-total(r), r[key]))
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({**{c: r.get(c, "") for c in cols}, "total": f"{total(r):.2f}"})
    return out.getvalue()
