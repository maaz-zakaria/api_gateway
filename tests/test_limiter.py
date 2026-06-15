import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gateway.limiter import MemoryStore, TokenBucket, SlidingWindow


def test_token_bucket_allows_up_to_capacity():
    tb = TokenBucket(MemoryStore(), capacity=3, refill_rate=0.0)
    results = [tb.allow("c1")[0] for _ in range(5)]
    assert results == [True, True, True, False, False]


def test_token_bucket_refills_over_time():
    tb = TokenBucket(MemoryStore(), capacity=2, refill_rate=10.0)
    assert tb.allow("c2")[0] is True
    assert tb.allow("c2")[0] is True
    assert tb.allow("c2")[0] is False  
    time.sleep(0.25)                    
    assert tb.allow("c2")[0] is True


def test_sliding_window_blocks_after_limit():
    sw = SlidingWindow(MemoryStore(), limit=3, window=60)
    results = [sw.allow("c3")[0] for _ in range(4)]
    assert results == [True, True, True, False]


def test_clients_are_isolated():
    tb = TokenBucket(MemoryStore(), capacity=1, refill_rate=0.0)
    assert tb.allow("Ananya")[0] is True
    assert tb.allow("Rahul")[0] is True 
    assert tb.allow("Ananya")[0] is False
