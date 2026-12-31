import json
import logging
import re
import sys
import time

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Request
from fastapi.responses import Response
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)


HTTP_REQUESTS = Counter(
    "securestream_http_requests_total",
    "Total API requests",
    ["method", "route", "status"],
)

HTTP_DURATION = Histogram(
    "securestream_http_request_duration_seconds",
    "API request duration in seconds",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)


logger = logging.getLogger("securestream.api")
logger.setLevel(logging.INFO)
logger.propagate = False

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter("%(message)s"))

if not logger.handlers:
    logger.addHandler(handler)


def install_observability(app):

    @app.middleware("http")
    async def observe_request(request: Request, call_next):
        incoming = request.headers.get("X-Request-ID", "")

        if re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", incoming):
            request_id = incoming
        else:
            request_id = uuid4().hex

        request.state.request_id = request_id

        started = time.perf_counter()
        status = 500

        try:
            response = await call_next(request)
            status = response.status_code

            response.headers["X-Request-ID"] = request_id

            return response

        finally:
            if request.url.path.startswith("/api/"):
                duration = time.perf_counter() - started

                route = getattr(
                    request.scope.get("route"),
                    "path",
                    "unmatched",
                )

                HTTP_REQUESTS.labels(
                    request.method,
                    route,
                    str(status),
                ).inc()

                HTTP_DURATION.labels(
                    request.method,
                    route,
                ).observe(duration)

                logger.info(json.dumps({
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "level": "ERROR" if status >= 500 else "INFO",
                    "service": "api",
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "route": route,
                    "status": status,
                    "duration_ms": round(duration * 1000, 3),
                }, separators=(",", ":")))

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(
            content=generate_latest(),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )


def log_job_accepted(job_id, request_id):
    logger.info(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": "INFO",
        "service": "api",
        "event": "job_accepted",
        "job_id": str(job_id),
        "request_id": str(request_id),
    }))
