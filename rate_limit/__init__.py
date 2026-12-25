"""A token bucket with a caller-supplied clock.

The bucket holds at most ``capacity`` tokens and refills at a steady rate. A send
costs tokens; when there are not enough, it is refused. That gives a burst
allowance and a long-term average in one object, which is what a radio or an API
client usually needs.

Time is passed in by the caller, in seconds, so the behaviour is testable and the
same code works on a device tick and on a desktop clock.

Pure Python, no dependencies.
"""

from .bucket import Bucket, RateLimitError

__all__ = ["Bucket", "RateLimitError"]

__version__ = "0.1.0"
