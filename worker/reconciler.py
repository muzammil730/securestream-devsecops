import logging
import os
import sys
import time

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import text

from worker.celery_app import celery_app
from worker.database import get_worker_engine
from worker.tasks import finish_job
from worker.metrics import start_metrics


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

INTERVAL = int(os.getenv("RECONCILE_INTERVAL_SECONDS", "60"))
QUEUED_STALE = int(os.getenv("QUEUED_STALE_SECONDS", "120"))
RUNNING_STALE = int(os.getenv("RUNNING_STALE_SECONDS", "120"))


def reconcile():
    engine = get_worker_engine()
    now = datetime.now(timezone.utc)

    queued_cutoff = now - timedelta(seconds=QUEUED_STALE)
    running_cutoff = now - timedelta(seconds=RUNNING_STALE)

    with engine.connect() as connection:
        queued = connection.execute(text("""
            SELECT id
            FROM jobs
            WHERE status = 'queued'
              AND updated_at < :cutoff
            ORDER BY updated_at
            LIMIT 50
        """), {
            "cutoff": queued_cutoff,
        }).scalars().all()

        running = connection.execute(text("""
            SELECT id, lease_token
            FROM jobs
            WHERE status = 'running'
              AND COALESCE(heartbeat_at, updated_at) < :cutoff
            ORDER BY updated_at
            LIMIT 50
        """), {
            "cutoff": running_cutoff,
        }).mappings().all()

    requeued = 0
    released = 0

    for job_id in queued:
        with engine.begin() as connection:
            result = connection.execute(text("""
                UPDATE jobs
                SET updated_at = NOW()
                WHERE id = :id
                  AND status = 'queued'
                  AND updated_at < :cutoff
            """), {
                "id": job_id,
                "cutoff": queued_cutoff,
            })

            claimed = result.rowcount == 1

        if not claimed:
            continue

        try:
            celery_app.send_task(
                "securestream.generate",
                args=[str(job_id)],
                retry=False,
            )
            requeued += 1
            logger.info("Recovered queued job_id=%s", job_id)

        except Exception:
            logger.warning("Queue unavailable; will retry recovery")
            break

    for job in running:
        try:
            finalized = finish_job(
                job["id"],
                job["lease_token"],
                "failed",
                error="Worker heartbeat expired; credit released",
                stale_before=running_cutoff,
            )

            if finalized:
                released += 1
                logger.warning(
                    "Recovered abandoned job_id=%s",
                    job["id"],
                )

        except Exception as exc:
            logger.error(
                "Reconciliation failed job_id=%s error_type=%s",
                job["id"], type(exc).__name__,
            )

    logger.info(
        "Reconciliation completed requeued=%s released=%s",
        requeued, released,
    )

    Path("/tmp/reconciler-heartbeat").touch()


def main():
    if "--once" in sys.argv:
        reconcile()
        return

    start_metrics()

    while True:
        try:
            reconcile()
        except Exception as exc:
            logger.error(
                "Reconciliation cycle failed error_type=%s",
                type(exc).__name__,
            )

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
