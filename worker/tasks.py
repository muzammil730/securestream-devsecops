import json
import logging
import os
import random
import time

from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import text

from worker.celery_app import celery_app
from worker.database import get_worker_engine


logger = logging.getLogger(__name__)

MIN_SECONDS = int(os.getenv("GENERATION_MIN_SECONDS", "30"))
MAX_SECONDS = int(os.getenv("GENERATION_MAX_SECONDS", "90"))
MAX_RETRIES = int(os.getenv("MAX_JOB_RETRIES", "3"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "/srv/app/outputs"))


def claim_job(job_id, lease):
    with get_worker_engine().begin() as connection:
        job = connection.execute(text("""
            UPDATE jobs
            SET status = 'running',
                attempts = attempts + 1,
                lease_token = :lease,
                heartbeat_at = NOW(),
                updated_at = NOW(),
                error_message = NULL
            WHERE id = :id
              AND status = 'queued'
            RETURNING id, user_id, product_name,
                      description, attempts,
                      simulation_mode, request_id
        """), {
            "id": job_id,
            "lease": lease,
        }).mappings().one_or_none()

        return dict(job) if job else None


def heartbeat(job_id, lease):
    with get_worker_engine().begin() as connection:
        result = connection.execute(text("""
            UPDATE jobs
            SET heartbeat_at = NOW()
            WHERE id = :id
              AND lease_token = :lease
              AND status = 'running'
        """), {
            "id": job_id,
            "lease": lease,
        })

        return result.rowcount == 1


def finish_job(
    job_id, lease, status,
    output=None, error=None, stale_before=None
):
    assert status in ("succeeded", "failed")

    with get_worker_engine().begin() as connection:
        job = connection.execute(text("""
            SELECT user_id, cost
            FROM jobs
            WHERE id = :id
              AND lease_token IS NOT DISTINCT FROM :lease
              AND status = 'running'
              AND (
                  CAST(:stale_before AS timestamptz) IS NULL
                  OR COALESCE(heartbeat_at, updated_at)
                     < CAST(:stale_before AS timestamptz)
              )
            FOR UPDATE
        """), {
            "id": job_id,
            "lease": lease,
            "stale_before": stale_before,
        }).mappings().one_or_none()

        if job is None:
            return False

        cost = job["cost"]
        charge = cost if status == "succeeded" else 0

        result = connection.execute(text("""
            UPDATE users
            SET reserved_credits = reserved_credits - :cost,
                credit_balance = credit_balance - :charge
            WHERE id = :uid
              AND reserved_credits >= :cost
              AND credit_balance >= :charge
        """), {
            "uid": job["user_id"],
            "cost": cost,
            "charge": charge,
        })

        if result.rowcount != 1:
            raise RuntimeError("Credit integrity violation")

        connection.execute(text("""
            INSERT INTO credit_transactions
                (user_id, job_id, transaction_type, amount)
            VALUES (:uid, :id, :kind, :amount)
        """), {
            "uid": job["user_id"],
            "id": job_id,
            "kind": "capture" if charge else "release",
            "amount": cost,
        })

        connection.execute(text("""
            UPDATE jobs
            SET status = :status,
                output_path = :output,
                error_message = :error,
                lease_token = NULL,
                heartbeat_at = NULL,
                completed_at = NOW(),
                updated_at = NOW()
            WHERE id = :id
        """), {
            "id": job_id,
            "status": status,
            "output": output,
            "error": error,
        })

    return True


def mark_retry(job_id, lease):
    with get_worker_engine().begin() as connection:
        result = connection.execute(text("""
            UPDATE jobs
            SET status = 'queued',
                lease_token = NULL,
                heartbeat_at = NULL,
                error_message = 'Retry scheduled',
                updated_at = NOW()
            WHERE id = :id
              AND lease_token = :lease
              AND status = 'running'
        """), {
            "id": job_id,
            "lease": lease,
        })

        return result.rowcount == 1


@celery_app.task(name="securestream.generate")
def generate_job(job_id):
    job_id = UUID(str(job_id))
    lease = uuid4()

    job = claim_job(job_id, lease)

    if job is None:
        logger.info("Duplicate or finalized job skipped: %s", job_id)
        return

    logger.info(
        "Generation started job_id=%s request_id=%s attempt=%s",
        job_id, job["request_id"], job["attempts"]
    )

    try:
        duration = random.randint(MIN_SECONDS, MAX_SECONDS)
        deadline = time.monotonic() + duration

        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            time.sleep(max(0, min(5, remaining)))

            if not heartbeat(job_id, lease):
                return

        if job["simulation_mode"] == "fail":
            raise RuntimeError("Simulated generation failure")

        if (
            job["simulation_mode"] == "retry_once"
            and job["attempts"] == 1
        ):
            raise RuntimeError("Simulated transient failure")

        filename = f"{job_id}-{lease}.json"

        output = {
            "job_id": str(job_id),
            "product_name": job["product_name"],
            "description": job["description"],
            "generation_seconds": duration,
            "type": "simulated_video_generation",
            "message": "Simulated generation completed successfully",
        }

        with (OUTPUT_DIR / filename).open("x") as file:
            json.dump(output, file, indent=2)

    except Exception as exc:
        logger.warning(
            "Generation failed job_id=%s request_id=%s error_type=%s",
            job_id, job["request_id"], type(exc).__name__
        )

        if job["attempts"] <= MAX_RETRIES:
            if mark_retry(job_id, lease):
                try:
                    generate_job.apply_async(
                        args=[str(job_id)],
                        countdown=5,
                    )
                except Exception:
                    logger.error(
                        "Retry dispatch failed job_id=%s", job_id
                    )
        else:
            finish_job(
                job_id,
                lease,
                "failed",
                error="Generation failed after retry limit",
            )

        return

    if finish_job(job_id, lease, "succeeded", output=filename):
        logger.info(
            "Generation completed job_id=%s request_id=%s",
            job_id, job["request_id"]
        )
