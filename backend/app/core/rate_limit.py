"""In-memory sliding-window rate limiter for authentication endpoints."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

_REQUEST_LOG: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear stored rate-limit buckets (used by tests)."""
    _REQUEST_LOG.clear()


def enforce_auth_rate_limit(
    request: Request,
    *,
    bucket: str,
    max_requests: int = 30,
    window_seconds: int = 60,
) -> None:
    """Enforce per-IP sliding-window rate limiting on sensitive auth endpoints."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"{bucket}:{client_ip}"
    now = time.monotonic()
    cutoff = now - window_seconds

    q = _REQUEST_LOG[key]
    while q and q[0] < cutoff:
        q.popleft()

    if len(q) >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please try again shortly.",
        )
    q.append(now)
