"""Lightweight per-IP sliding-window rate limiter and security headers middleware."""

from __future__ import annotations

import collections
import time
from collections.abc import Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

_RATE_LIMITED_PREFIXES = (
    "/api/v1/daily",
    "/api/v1/checkin",
    "/api/v1/examen",
    "/api/v1/confession-prep",
    "/api/v1/lectio",
    "/api/v1/audio/voice-note",
)

_MAX_TRACKED_CLIENTS_BEFORE_PRUNE = 512

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=()",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self' data:; "
        "connect-src 'self'; "
        "media-src 'self'; "
        "manifest-src 'self'; "
        "worker-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'self'"
    ),
}


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Protects LLM & TTS endpoints from burst abuse and adds standard HTTP security headers."""

    def __init__(
        self,
        app,
        *,
        requests_per_minute: int = 30,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(app)
        self.requests_per_minute = max(0, requests_per_minute)
        self.clock = clock
        self._buckets: dict[str, collections.deque[float]] = collections.defaultdict(
            collections.deque
        )

    def _is_limited_path(self, path: str) -> bool:
        return any(path.startswith(prefix) for prefix in _RATE_LIMITED_PREFIXES)

    def _prune_stale_buckets(self, now: float) -> None:
        """Drop buckets whose last request is outside the sliding window to bound memory."""
        cutoff = now - 60.0
        stale = [
            client
            for client, bucket in self._buckets.items()
            if not bucket or bucket[-1] < cutoff
        ]
        for client in stale:
            del self._buckets[client]

    async def dispatch(self, request: Request, call_next):
        rate_limit_headers: dict[str, str] = {}
        if self.requests_per_minute > 0 and self._is_limited_path(request.url.path):
            client_ip = request.client.host if request.client else "unknown"
            now = self.clock()
            if len(self._buckets) > _MAX_TRACKED_CLIENTS_BEFORE_PRUNE:
                self._prune_stale_buckets(now)
            cutoff = now - 60.0
            bucket = self._buckets[client_ip]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.requests_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded. Please pause a moment before sending another request."
                    },
                    headers={
                        "Retry-After": "60",
                        "X-RateLimit-Limit": str(self.requests_per_minute),
                        "X-RateLimit-Remaining": "0",
                    },
                )
            bucket.append(now)
            rate_limit_headers = {
                "X-RateLimit-Limit": str(self.requests_per_minute),
                "X-RateLimit-Remaining": str(max(0, self.requests_per_minute - len(bucket))),
            }

        response = await call_next(request)
        for header, value in rate_limit_headers.items():
            response.headers.setdefault(header, value)
        for header, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        if request.url.scheme == "https":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
