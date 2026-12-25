"""A device that wants to send more often than the link allows.

The radio in this simulation takes a burst of 5 packets and then settles at
2 packets per second. The sensor wants to send on every 100 ms tick, which is
five times too fast, so most sends are refused and the demo shows how long the
sender has to wait before each refused one would fit.

Everything here is synthetic: a fixed tick, no radio, no hardware.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rate_limit import Bucket  # noqa: E402

CAPACITY = 5.0
REFILL_PER_SECOND = 2.0
TICK_SECONDS = 0.1
TICKS = 40


def main() -> None:
    bucket = Bucket(capacity=CAPACITY, refill_per_second=REFILL_PER_SECOND)
    sent = 0
    refused = 0

    print("capacity %.1f packets, refill %.1f packets/s, offered every %.0f ms"
          % (CAPACITY, REFILL_PER_SECOND, TICK_SECONDS * 1000))
    print()
    print("%6s  %8s  %8s  %10s" % ("t (s)", "decision", "tokens", "wait (ms)"))

    for tick in range(TICKS):
        now = round(tick * TICK_SECONDS, 3)
        if bucket.allow(now=now, cost=1.0):
            sent += 1
            print("%6.1f  %8s  %8.3f  %10s" % (now, "send", bucket.tokens(), "-"))
        else:
            refused += 1
            wait_ms = bucket.wait_time(now=now, cost=1.0) * 1000.0
            print("%6.1f  %8s  %8.3f  %10.0f" % (now, "hold", bucket.tokens(), wait_ms))

    print()
    print("offered %d, sent %d, held %d" % (TICKS, sent, refused))
    print("achieved %.2f packets/s over %.1f s" % (sent / (TICKS * TICK_SECONDS),
                                                   TICKS * TICK_SECONDS))


if __name__ == "__main__":
    main()
