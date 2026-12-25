import pytest

from rate_limit import Bucket, RateLimitError


def bucket():
    return Bucket(capacity=5.0, refill_per_second=2.0)


def test_a_new_bucket_is_full():
    b = bucket()
    assert b.tokens() == pytest.approx(5.0)


def test_allowing_a_send_takes_one_token():
    b = bucket()
    assert b.allow(cost=1.0) is True
    assert b.tokens() == pytest.approx(4.0)


def test_the_bucket_runs_empty_and_refuses():
    b = bucket()
    for _ in range(5):
        assert b.allow() is True
    assert b.allow() is False
    assert b.tokens() == pytest.approx(0.0)


def test_refill_is_linear_in_time():
    b = bucket()
    for _ in range(5):
        b.allow()
    assert b.tokens(1.0) == pytest.approx(2.0)
    assert b.tokens(2.0) == pytest.approx(4.0)


def test_refill_stops_at_capacity():
    b = bucket()
    assert b.tokens(100.0) == pytest.approx(5.0)


def test_fractional_time_refills_fractionally():
    b = Bucket(capacity=1.0, refill_per_second=2.0)
    assert b.allow() is True
    assert b.tokens(0.25) == pytest.approx(0.5)
    assert b.allow() is False
    assert b.tokens(0.5) == pytest.approx(1.0)
    assert b.allow() is True
    assert b.tokens() == pytest.approx(0.0)


def test_wait_time_when_the_bucket_is_empty():
    b = Bucket(capacity=2.0, refill_per_second=2.0)
    b.allow()
    b.allow()
    assert b.wait_time(cost=1.0) == pytest.approx(0.5)
    assert b.wait_time(cost=2.0) == pytest.approx(1.0)


def test_wait_time_is_zero_when_tokens_are_available():
    assert bucket().wait_time(cost=1.0) == 0.0


def test_a_cost_larger_than_the_bucket_is_refused():
    b = bucket()
    with pytest.raises(RateLimitError):
        b.allow(cost=6.0)
    with pytest.raises(RateLimitError):
        b.wait_time(cost=6.0)


def test_time_may_not_go_backwards():
    b = bucket()
    b.tokens(5.0)
    with pytest.raises(RateLimitError):
        b.tokens(4.0)


def test_reset_fills_the_bucket():
    b = bucket()
    for _ in range(5):
        b.allow()
    b.reset()
    assert b.tokens() == pytest.approx(5.0)


def test_an_initial_token_count_is_honoured():
    b = Bucket(capacity=5.0, refill_per_second=1.0, tokens=2.0)
    assert b.tokens() == pytest.approx(2.0)
    b = Bucket(capacity=5.0, refill_per_second=1.0, tokens=99.0)
    assert b.tokens() == pytest.approx(5.0)


def test_configuration_validation():
    with pytest.raises(RateLimitError):
        Bucket(capacity=0, refill_per_second=1.0)
    with pytest.raises(RateLimitError):
        Bucket(capacity=1.0, refill_per_second=0)
    with pytest.raises(RateLimitError):
        Bucket(capacity=1.0, refill_per_second=1.0, tokens=-1.0)
    with pytest.raises(RateLimitError):
        Bucket(capacity=1.0, refill_per_second=1.0).allow(cost=0)


def test_repr_shows_the_state():
    text = repr(bucket())
    assert "capacity=5" in text
    assert "refill_per_second=2" in text
