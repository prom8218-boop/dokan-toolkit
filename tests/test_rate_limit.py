from dokan_toolkit.rate_limit import TokenBucketLimiter


def test_burst_then_block_with_retry_after():
    lim = TokenBucketLimiter(capacity=3, refill_per_second=1.0)
    assert [lim.allow("ip1", now=0).allowed for _ in range(3)] == [True, True, True]
    blocked = lim.allow("ip1", now=0)
    assert not blocked.allowed and blocked.retry_after_seconds == 1.0
    assert lim.allow("ip1", now=1).allowed
    assert lim.allow("other", now=0).allowed  # per-key isolation


def test_prune_sheds_oldest_keys():
    lim = TokenBucketLimiter(capacity=1, refill_per_second=1.0)
    for i in range(5):
        lim.allow(f"k{i}", now=float(i))
    lim.prune(max_keys=2)
    assert len(lim._buckets) == 2
