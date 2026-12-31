import logging

from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import (
    APIRouter, BackgroundTasks, Depends,
    Header, HTTPException, Request, Query,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import get_settings
from app.database import get_db, set_user_context
from worker.celery_app import celery_app


router = APIRouter(prefix="/api", tags=["jobs"])
logger = logging.getLogger(__name__)
OUTPUT_DIR = Path("/srv/app/outputs")

JOB_FIELDS = """
    id AS job_id, product_name, description,
    status, cost, attempts, retry_of,
    simulation_mode, error_message,
    created_at, updated_at, completed_at
"""


class GenerateRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    product_name: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=4000)
    retry_of: UUID | None = None
    simulation_mode: Literal[
        "success", "fail", "retry_once"
    ] = "success"


def dispatch_job(job_id):
    try:
        celery_app.send_task(
            "securestream.generate",
            args=[str(job_id)],
            retry=False,
        )
    except Exception:
        logger.error("Queue dispatch failed job_id=%s", job_id)


@router.post("/generate", status_code=202)
def generate(
    payload: GenerateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    idempotency_key: Annotated[
        str, Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
            pattern=r"^[A-Za-z0-9._-]+$",
        )
    ],
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    uid = user["id"]

    if (
        payload.simulation_mode != "success"
        and settings.app_env != "development"
    ):
        raise HTTPException(403, "Simulation mode unavailable")

    set_user_context(db, uid)

    account = db.execute(text("""
        SELECT id, credit_balance, reserved_credits
        FROM users
        WHERE id = :uid
        FOR UPDATE
    """), {"uid": uid}).mappings().one()

    existing = db.execute(text(f"""
        SELECT {JOB_FIELDS}
        FROM jobs
        WHERE user_id = :uid
          AND idempotency_key = :key
    """), {
        "uid": uid,
        "key": idempotency_key,
    }).mappings().one_or_none()

    if existing:
        if (
            existing["product_name"] != payload.product_name
            or existing["description"] != payload.description
            or existing["simulation_mode"] != payload.simulation_mode
            or existing["retry_of"] != payload.retry_of
        ):
            raise HTTPException(409, "Idempotency key already used")

        result = dict(existing)
        db.commit()
        return result

    if payload.retry_of:
        original = db.execute(text("""
            SELECT status
            FROM jobs
            WHERE id = :id AND user_id = :uid
        """), {
            "id": payload.retry_of,
            "uid": uid,
        }).mappings().one_or_none()

        if original is None:
            raise HTTPException(404, "Original job not found")

        if original["status"] != "failed":
            raise HTTPException(409, "Only failed jobs can be retried")

    cost = settings.job_cost
    available = (
        account["credit_balance"]
        - account["reserved_credits"]
    )

    if available < cost:
        raise HTTPException(402, "Insufficient available credits")

    job_id = uuid4()
    request_id = getattr(
        request.state, "request_id", None
    ) or str(uuid4())

    db.execute(text("""
        UPDATE users
        SET reserved_credits = reserved_credits + :cost
        WHERE id = :uid
    """), {
        "cost": cost,
        "uid": uid,
    })

    job = db.execute(text(f"""
        INSERT INTO jobs (
            id, user_id, product_name, description,
            cost, idempotency_key, request_id,
            retry_of, simulation_mode
        )
        VALUES (
            :id, :uid, :name, :description,
            :cost, :key, :request_id,
            :retry_of, :mode
        )
        RETURNING {JOB_FIELDS}
    """), {
        "id": job_id,
        "uid": uid,
        "name": payload.product_name,
        "description": payload.description,
        "cost": cost,
        "key": idempotency_key,
        "request_id": request_id,
        "retry_of": payload.retry_of,
        "mode": payload.simulation_mode,
    }).mappings().one()

    db.execute(text("""
        INSERT INTO credit_transactions
            (user_id, job_id, transaction_type, amount)
        VALUES (:uid, :id, 'reserve', :cost)
    """), {
        "uid": uid,
        "id": job_id,
        "cost": cost,
    })

    result = dict(job)

    db.commit()

    from app.observability import log_job_accepted

    log_job_accepted(job_id, request.state.request_id)

    background_tasks.add_task(dispatch_job, job_id)

    return result


@router.get("/jobs")
def list_jobs(
    limit: int = Query(default=50, ge=1, le=100),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(text(f"""
        SELECT {JOB_FIELDS}
        FROM jobs
        WHERE user_id = :uid
        ORDER BY created_at DESC
        LIMIT :limit
    """), {
        "uid": user["id"],
        "limit": limit,
    }).mappings().all()

    return [dict(row) for row in rows]


@router.get("/jobs/{job_id}")
def get_job(
    job_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.execute(text(f"""
        SELECT {JOB_FIELDS}
        FROM jobs
        WHERE id = :id AND user_id = :uid
    """), {
        "id": job_id,
        "uid": user["id"],
    }).mappings().one_or_none()

    if job is None:
        raise HTTPException(404, "Job not found")

    return dict(job)


@router.get("/jobs/{job_id}/output")
def download_output(
    job_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.execute(text("""
        SELECT status, output_path
        FROM jobs
        WHERE id = :id AND user_id = :uid
    """), {
        "id": job_id,
        "uid": user["id"],
    }).mappings().one_or_none()

    if job is None:
        raise HTTPException(404, "Job not found")

    if job["status"] != "succeeded":
        raise HTTPException(409, "Output not ready")

    filename = job["output_path"]

    if not filename or Path(filename).name != filename:
        raise HTTPException(404, "Output unavailable")

    path = (OUTPUT_DIR / filename).resolve()

    if not path.is_relative_to(OUTPUT_DIR.resolve()):
        raise HTTPException(404, "Output unavailable")

    if not path.is_file():
        raise HTTPException(404, "Output unavailable")

    return FileResponse(
        path,
        media_type="application/json",
        filename=f"securestream-{job_id}.json",
        headers={"Cache-Control": "no-store"},
    )
