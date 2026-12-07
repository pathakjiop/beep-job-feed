"""Tiny in-memory sliding-window rate limiter (one process only)."""

import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, limit=120, window=60.0):
        self.limit, self.window = limit, window
        self.hits = defaultdict(deque)

    def check(self, key):
        """Record a hit. Returns 0 if allowed, else seconds until the next slot."""
        now = time.monotonic()
        if len(self.hits) > 10_000:                 # drop idle clients
            self.hits = defaultdict(deque, {k: q for k, q in self.hits.items()
                                            if q and now - q[-1] < self.window})
        queue = self.hits[key]
        while queue and now - queue[0] >= self.window:
            queue.popleft()
        if len(queue) >= self.limit:
            return max(1, int(self.window - (now - queue[0])) + 1)
        queue.append(now)
        return 0

    def reset(self):
        self.hits.clear()
