"""Buffered writer that flushes on size and on demand, plus a circular buffer."""


class BufferedWriter:
    """Collects writes in memory and passes them to `sink` in batches.

    `sink` is any callable taking bytes (a file's write, a socket's sendall).
    """

    def __init__(self, sink, max_bytes=4096):
        if max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        self.sink = sink
        self.max_bytes = max_bytes
        self.buf = bytearray()
        self.closed = False

    def write(self, data: bytes):
        if self.closed:
            raise ValueError("write to closed writer")
        self.buf += data
        while len(self.buf) >= self.max_bytes:
            chunk = bytes(self.buf[:self.max_bytes])
            del self.buf[:self.max_bytes]
            self.sink(chunk)

    def flush(self):
        if self.buf:
            self.sink(bytes(self.buf))
            self.buf.clear()

    def close(self):
        if not self.closed:
            self.flush()
            self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class RingBuffer:
    """Fixed-size buffer that keeps the newest `capacity` items.

    Writes never block; when full the oldest item is overwritten. This is how
    "keep the last N log lines for a crash dump" works.
    """

    def __init__(self, capacity):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.data = [None] * capacity
        self.capacity = capacity
        self.start = 0      # index of the oldest item
        self.size = 0

    def append(self, item):
        end = (self.start + self.size) % self.capacity
        self.data[end] = item
        if self.size < self.capacity:
            self.size += 1
        else:
            self.start = (self.start + 1) % self.capacity   # overwrote the oldest

    def items(self):
        return [self.data[(self.start + i) % self.capacity] for i in range(self.size)]

    def __len__(self):
        return self.size
