import os
import time
from threading import Thread

import redis

from sqlalchemy import text
from prometheus_client import Gauge, start_http_server

from worker.database import get_worker_engine
from worker.celery_app import celery_app


QUEUE_LENGTH = Gauge(
    "securestream_queue_length",
    "Pending messages in Redis generation queue"
)

JOBS = Gauge(
    "securestream_jobs",
    "Database jobs grouped by state",
    ["status"]
)

RECENT_OUTCOMES = Gauge(
    "securestream_job_outcomes_recent",
    "Completed jobs within the last five minutes",
    ["status"]
)

WORKER_UP = Gauge(
    "securestream_worker_up",
    "Whether at least one Celery worker responds"
)

DEPENDENCY_UP = Gauge(
    "securestream_dependency_up",
    "Dependency connectivity status",
    ["dependency"]
)

STATES = ["queued", "running", "succeeded", "failed"]

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    password=os.environ["REDIS_PASSWORD"],
    socket_connect_timeout=2,
    socket_timeout=2,
)


def collect():
    while True:
        try:
            with get_worker_engine().connect() as connection:
                rows = connection.execute(text("""
                    SELECT status,
                           COUNT(*) AS total,
                           COUNT(*) FILTER (
                               WHERE completed_at >=
                               NOW() - INTERVAL '5 minutes'
                           ) AS recent
                    FROM jobs
                    GROUP BY status
                """)).mappings().all()

            counts = {row["status"]: row for row in rows}

            for state in STATES:
                JOBS.labels(state).set(
                    counts.get(state, {}).get("total", 0)
                )

            for state in ["succeeded", "failed"]:
                RECENT_OUTCOMES.labels(state).set(
                    counts.get(state, {}).get("recent", 0)
                )

            DEPENDENCY_UP.labels("postgres").set(1)

        except Exception:
            DEPENDENCY_UP.labels("postgres").set(0)

            for state in STATES:
                JOBS.labels(state).set(float("nan"))

            for state in ["succeeded", "failed"]:
                RECENT_OUTCOMES.labels(state).set(float("nan"))

        try:
            QUEUE_LENGTH.set(
                redis_client.llen("generation")
            )

            DEPENDENCY_UP.labels("redis").set(1)

            workers = celery_app.control.inspect(timeout=2).ping()

            WORKER_UP.set(1 if workers else 0)

        except Exception:
            DEPENDENCY_UP.labels("redis").set(0)
            QUEUE_LENGTH.set(float("nan"))
            WORKER_UP.set(0)

        time.sleep(15)


def start_metrics():
    start_http_server(9100, addr="0.0.0.0")

    Thread(
        target=collect,
        daemon=True,
        name="metrics-collector",
    ).start()
