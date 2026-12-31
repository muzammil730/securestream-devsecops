from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)


@router.get(
    "/stats",
    dependencies=[Depends(require_admin)],
)
def admin_stats(db: Session = Depends(get_db)):
    counts = {
        "queued": 0,
        "running": 0,
        "succeeded": 0,
        "failed": 0,
    }

    rows = db.execute(
        text(
            "SELECT job_status, total "
            "FROM public.admin_job_counts()"
        )
    ).mappings()

    for row in rows:
        counts[row["job_status"]] = row["total"]

    return {
        "jobs_by_status": counts,
        "total_jobs": sum(counts.values()),
    }
