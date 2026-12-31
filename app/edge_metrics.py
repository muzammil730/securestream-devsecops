import json
import socket

from prometheus_client import Counter, start_http_server

REQUESTS = Counter(
    "securestream_edge_requests",
    "HTTP requests observed at the edge",
    ["status"],
)

RATE_LIMITED = Counter(
    "securestream_edge_rate_limited",
    "Requests rejected by the edge rate limiter",
)

FORBIDDEN = Counter(
    "securestream_edge_forbidden",
    "HTTP 403 responses observed at the edge",
)

start_http_server(9300)

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    sock.bind(("0.0.0.0", 5514))

    print("Edge metrics collector ready", flush=True)

    while True:
        payload, _ = sock.recvfrom(65535)

        try:
            message = payload.decode("utf-8")
            event = json.loads(message[message.index("{"):])

            if event.get("event") != "edge_request":
                continue

            status = int(event["status"])

            if not 100 <= status <= 599:
                continue

            REQUESTS.labels(status=str(status)).inc()

            if status == 429 and event.get("rate_limit") == "REJECTED":
                RATE_LIMITED.inc()

            if status == 403:
                FORBIDDEN.inc()

        except (ValueError, KeyError, TypeError):
            continue
