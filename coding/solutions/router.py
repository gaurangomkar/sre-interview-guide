"""URL router with wildcards and precedence, plus middleware.

Patterns are split on "/". A segment can be:
- a literal:  users
- a param:    :id       (matches one segment, captured)
- a wildcard: *         (matches the rest of the path, one or more segments)

Precedence when several routes match: literal beats param beats wildcard,
compared segment by segment from the left. A trie gives this for free by
trying children in that order and backtracking.
"""


class Node:
    def __init__(self):
        self.literal = {}
        self.param = None       # (name, Node)
        self.wildcard = None    # handler
        self.handler = None


class Router:
    def __init__(self):
        self.root = Node()
        self.middleware = []

    def add(self, pattern, handler):
        node = self.root
        segs = [s for s in pattern.split("/") if s]
        for i, s in enumerate(segs):
            if s == "*":
                if i != len(segs) - 1:
                    raise ValueError("* must be the last segment")
                node.wildcard = handler
                return
            if s.startswith(":"):
                if node.param is None:
                    node.param = (s[1:], Node())
                elif node.param[0] != s[1:]:
                    raise ValueError(f"conflicting param names at {pattern}")
                node = node.param[1]
            else:
                node = node.literal.setdefault(s, Node())
        node.handler = handler

    def use(self, mw):
        """mw(request, next_fn) -> response"""
        self.middleware.append(mw)

    def _find(self, node, segs, i, params):
        if i == len(segs):
            return (node.handler, params) if node.handler else None
        s = segs[i]
        if s in node.literal:
            r = self._find(node.literal[s], segs, i + 1, params)
            if r:
                return r
        if node.param:
            name, child = node.param
            r = self._find(child, segs, i + 1, {**params, name: s})
            if r:
                return r
        if node.wildcard:
            return node.wildcard, {**params, "*": "/".join(segs[i:])}
        return None

    def resolve(self, path):
        segs = [s for s in path.split("?")[0].split("/") if s]
        return self._find(self.root, segs, 0, {})

    def dispatch(self, path):
        found = self.resolve(path)
        if not found:
            def endpoint(req):
                return (404, "not found")
        else:
            handler, params = found

            def endpoint(req):
                return handler(req, **params)
        call = endpoint
        for mw in reversed(self.middleware):
            call = _wrap(mw, call)
        return call({"path": path})


def _wrap(mw, nxt):
    """Bind one middleware to the next callable in the chain."""
    def call(req):
        return mw(req, nxt)
    return call
