"""This code controls how many requests can come to the gateway.
It has two methods: token_bucket and sliding_window.
token_bucket allows small bursts of requests.
sliding_window is stricter and spreads requests evenly over time.
It can use Redis so multiple servers can share the same request count.
If Redis is not working, it uses normal memory, so the project can still run on a laptop.
"""
import time
import threading


class MemoryStore:
    """This is a small and safe dictionary system used instead of Redis.."""

    def __init__(self):
        self._data = {}
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            return self._data.get(key)

    def set(self, key, value):
        with self._lock:
            self._data[key] = value

    def incr_list(self, key, ts, window):
        # keep only timestamps that are still inside the window
        with self._lock:
            hits = self._data.get(key, [])
            cutoff = ts - window
            hits = [h for h in hits if h > cutoff]
            hits.append(ts)
            self._data[key] = hits
            return len(hits)


class TokenBucket:
    """
    Each user gets tokens; every request uses one token, and tokens refill over time.
    """

    def __init__(self, store, capacity, refill_rate):
        self.store = store
        self.capacity = capacity
        self.refill_rate = refill_rate

    def allow(self, client_id):
        key = "tb:" + client_id
        now = time.time()
        state = self.store.get(key)

        if state is None:
            tokens = self.capacity - 1
            self.store.set(key, (tokens, now))
            return True, tokens

        tokens, last = state
        # refill based on time passed since the last request
        elapsed = now - last
        tokens = min(self.capacity, tokens + elapsed * self.refill_rate)

        if tokens < 1:
            self.store.set(key, (tokens, now))
            return False, int(tokens)

        tokens -= 1
        self.store.set(key, (tokens, now))
        return True, int(tokens)


class SlidingWindow:
    """
    This system checks recent requests and counts how many happened in the last few seconds (window).
    """

    def __init__(self, store, limit, window):
        self.store = store
        self.limit = limit
        self.window = window

    def allow(self, client_id):
        key = "sw:" + client_id
        now = time.time()
        count = self.store.incr_list(key, now, self.window)
        if count > self.limit:
            return False, 0
        return True, self.limit - count


def build_limiter(store, config):
    strategy = config.get("strategy", "token_bucket")
    if strategy == "sliding_window":
        return SlidingWindow(
            store,
            limit=config.get("limit", 10),
            window=config.get("window", 60),
        )
    return TokenBucket(
        store,
        capacity=config.get("capacity", 10),
        refill_rate=config.get("refill_rate", 1.0),
    )
