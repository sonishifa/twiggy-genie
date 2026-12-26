from collections import Counter
from threading import Lock

from starlette.requests import Request

from twiggy.config import get_settings
from twiggy.core import clock
from twiggy.core.errors import DomainError

WINDOW_SECONDS = 60


class RateLimiter:
    """Counts requests per key in one-minute windows, in this process's memory."""

    def __init__(self, limit: int):
        self._limit = limit
        self._window = 0
        self._counts: Counter[str] = Counter()
        self._lock = Lock()

    def check(self, key: str) -> None:
        window = int(clock.utc_now().timestamp() // WINDOW_SECONDS)
        with self._lock:
            if window != self._window:
                self._window = window
                self._counts.clear()
            self._counts[key] += 1
            if self._counts[key] > self._limit:
                raise DomainError("RATE_LIMITED", "Too many attempts. Try again in a minute.")


class RateLimits:
    def __init__(self) -> None:
        self.login_per_email = RateLimiter(10)
        self.login_per_ip = RateLimiter(60)
        self.eval_token_per_ip = RateLimiter(120)
        self.places_per_user = RateLimiter(30)


def get_rate_limits(request: Request) -> RateLimits:
    return request.app.state.rate_limits


def get_client_ip(request: Request) -> str:
    return client_ip(request, get_settings().trusted_proxy_hops)


def client_ip(request: Request, trusted_hops: int) -> str:
    """Each trusted proxy appends one address, so count back from the end."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")
    if trusted_hops and forwarded[0] and len(forwarded) >= trusted_hops:
        return forwarded[-trusted_hops].strip()
    return request.client.host if request.client else "unknown"
