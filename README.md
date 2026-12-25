# token-bucket-rate-limiter

A small token bucket in pure Python, for pacing packets, MQTT publishes or API
calls. It gives you a burst allowance and a steady long-term rate in one object.

No dependencies. Time is supplied by the caller, so the same code runs against a
device tick counter and against a desktop clock, and the behaviour is testable
without sleeping.

## What a token bucket does

The bucket holds at most `capacity` tokens and refills at `refill_per_second`.
Every send costs one token (or more, if you price messages differently). If the
bucket has enough tokens the send goes ahead and they are taken; if not, the send
is refused and `wait_time()` tells you how long until it would fit.

The capacity is the burst: a sender that has been quiet can fire `capacity`
messages back to back. The refill rate is the average it is held to over time.

## Install

Copy the `rate_limit` directory into your project, or install it locally:

```
pip install -e .
```

There is nothing to compile and nothing to download.

## Use

```python
from rate_limit import Bucket

bucket = Bucket(capacity=5.0, refill_per_second=2.0)

now = 0.0  # seconds from a monotonic clock on your device

if bucket.allow(now=now, cost=1.0):
    radio.send(payload)
else:
    delay = bucket.wait_time(now=now, cost=1.0)
    schedule_retry(delay)
```

`now` must be monotonically increasing. On a microcontroller that is usually
`time.ticks_ms() / 1000.0`; on a host it is `time.monotonic()`. Passing a value
smaller than the last one raises `RateLimitError` instead of silently corrupting
the state, which is what a clock that wrapped or was re-synced looks like.

## API

| Call | Meaning |
| --- | --- |
| `Bucket(capacity, refill_per_second, now=0.0, tokens=None)` | Build a bucket. It starts full unless `tokens` is given. |
| `allow(now=None, cost=1.0)` | Take `cost` tokens if there are enough; returns `True` or `False`. |
| `wait_time(now=None, cost=1.0)` | Seconds until `cost` tokens would be available; `0.0` if they are available now. |
| `tokens(now=None)` | Tokens currently available, after refilling. |
| `reset(now=None)` | Fill the bucket back up. |
| `RateLimitError` | Raised for a bad configuration, a cost above capacity, or time going backwards. |

A cost larger than `capacity` can never be satisfied, so it raises
`RateLimitError` rather than making `wait_time()` return infinity.

## Demo

`examples/demo.py` simulates a sensor that wants to send on every 100 ms tick
while the radio allows a burst of 5 and then 2 packets per second. All numbers in
it are synthetic: a fixed tick and a made-up radio budget. No hardware is
involved.

```
python examples/demo.py
```

Output, which is identical on every run because the demo is fully deterministic:

```
capacity 5.0 packets, refill 2.0 packets/s, offered every 100 ms

 t (s)  decision    tokens   wait (ms)
   0.0      send     4.000           -
   0.1      send     3.200           -
   0.2      send     2.400           -
   0.3      send     1.600           -
   0.4      send     0.800           -
   0.5      send     0.000           -
   0.6      hold     0.200         400
   0.7      hold     0.400         300
   0.8      hold     0.600         200
   0.9      hold     0.800         100
   1.0      send     0.000           -
   1.1      hold     0.200         400
   1.2      hold     0.400         300
   1.3      hold     0.600         200
   1.4      hold     0.800         100
   1.5      send     0.000           -
   1.6      hold     0.200         400
   1.7      hold     0.400         300
   1.8      hold     0.600         200
   1.9      hold     0.800         100
   2.0      send     0.000           -
   2.1      hold     0.200         400
   2.2      hold     0.400         300
   2.3      hold     0.600         200
   2.4      hold     0.800         100
   2.5      send     0.000           -
   2.6      hold     0.200         400
   2.7      hold     0.400         300
   2.8      hold     0.600         200
   2.9      hold     0.800         100
   3.0      send     0.000           -
   3.1      hold     0.200         400
   3.2      hold     0.400         300
   3.3      hold     0.600         200
   3.4      hold     0.800         100
   3.5      send     0.000           -
   3.6      hold     0.200         400
   3.7      hold     0.400         300
   3.8      hold     0.600         200
   3.9      hold     0.800         100

offered 40, sent 12, held 28
achieved 3.00 packets/s over 4.0 s
```

The first half second sends five packets back to back, which is the burst. After
that the sender is held to one packet every 0.5 s, so 12 of the 40 offers get
through in four seconds and the average works out above the 2 packets/s refill
rate only because of that opening burst. Run it for longer and the average settles
on the refill rate.

## Tests

```
python -m pytest
```

14 tests cover the starting state, refill over elapsed time, the capacity cap,
fractional time steps, `allow()` and `wait_time()` when the bucket is short, a
cost larger than capacity, `reset()`, and time going backwards.

## Notes and limits

- Single-threaded. There is no locking; give each thread or task its own bucket,
  or guard it yourself.
- Floating point tokens. For very long uptimes and very fine rates, refill in
  larger steps rather than every millisecond.
- The clock is yours to supply. If your device's tick counter wraps, subtract the
  wrap in your own `now()` before handing the value to the bucket.
- This has been tested on a desktop only. Nothing here has been run on an ESP32
  or any other board, and the demo uses synthetic data, not a real radio.
