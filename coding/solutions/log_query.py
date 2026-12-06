"""Log-query matcher.

Input is a stream of lines. A line starting with "Q: " registers a query
(a set of words); any other line is a log line. For each log line, print the
ids of all queries whose words all appear in the line.

Naive: check every query against every line, O(queries * words).
Better: an inverted index from word -> query ids. For a log line, only
queries sharing at least one word are candidates; a query matches when the
count of its words seen in the line equals its size.
"""
from collections import defaultdict


class Matcher:
    def __init__(self):
        self.next_id = 1
        self.size = {}                      # query id -> number of distinct words
        self.index = defaultdict(set)       # word -> query ids

    def add_query(self, text):
        qid = self.next_id
        self.next_id += 1
        words = set(text.lower().split())
        self.size[qid] = len(words)
        for w in words:
            self.index[w].add(qid)
        return qid

    def match(self, line):
        hits = defaultdict(int)
        for w in set(line.lower().split()):
            for qid in self.index.get(w, ()):
                hits[qid] += 1
        return sorted(q for q, n in hits.items() if n == self.size[q] and n > 0)


def run(lines):
    """Yield output lines in the format the interview prompt used."""
    m = Matcher()
    for raw in lines:
        line = raw.rstrip("\n")
        if line.startswith("Q: "):
            yield f"ACK: {line[3:]}; ID={m.add_query(line[3:])}"
        else:
            ids = m.match(line)
            if ids:
                yield f"M: {line}; Q=" + ",".join(map(str, ids))
