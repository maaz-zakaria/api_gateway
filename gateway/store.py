"""
This system uses Redis to save data. If Redis does not work, it automatically uses normal memory and shows a warning. This keeps the application running smoothly instead of stopping.
"""

import time
import json

try:
    import redis
except ImportError:
    redis = None


def make_store(url):
    """Return a working store. Try Redis first, else MemoryStore."""
    from .limiter import MemoryStore

    if redis is None or not url:
        return MemoryStore(), "memory"

    try:
        client = redis.Redis.from_url(url, decode_responses=True)
        client.ping()
        return RedisStore(client), "redis"
    except Exception:
        return MemoryStore(), "memory"


class RedisStore:
    def __init__(self, client):
        self.client = client

    def get(self, key):
        raw = self.client.get(key)
        if raw is None:
            return None
        tokens, last = json.loads(raw)
        return (tokens, last)

    def set(self, key, value):
        tokens, last = value
        # expire after a while so idle clients don't stuck forever
        self.client.set(key, json.dumps([tokens, last]), ex=3600)

    def incr_list(self, key, ts, window):
        # use a sorted set: score is the timestamp
        pipe = self.client.pipeline()
        pipe.zadd(key, {str(ts): ts})
        pipe.zremrangebyscore(key, 0, ts - window)
        pipe.zcard(key)
        pipe.expire(key, window + 1)
        results = pipe.execute()
        return results[2]
