import pytest
from starlette.requests import Request

from twiggy.api.rate_limit import client_ip


@pytest.mark.parametrize(
    ("trusted_hops", "forwarded_for", "expected"),
    [
        (0, "1.1.1.1", "10.0.0.9"),
        (1, "6.6.6.6, 1.1.1.1", "1.1.1.1"),
        (2, "6.6.6.6, 1.1.1.1, 10.0.0.2", "1.1.1.1"),
        (1, None, "10.0.0.9"),
    ],
)
def test_client_ip_only_trusts_known_proxies(trusted_hops, forwarded_for, expected):
    headers = [(b"x-forwarded-for", forwarded_for.encode())] if forwarded_for else []
    request = Request({"type": "http", "headers": headers, "client": ("10.0.0.9", 1234)})
    assert client_ip(request, trusted_hops) == expected
