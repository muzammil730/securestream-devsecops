import json
import sys
from datetime import datetime, timezone


def emit_job_event(event, job_id, request_id=None,
                   level="INFO", **fields):
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "service": "worker",
        "event": event,
        "job_id": str(job_id),
        "request_id": str(request_id) if request_id else None,
        **fields,
    }

    print(
        json.dumps(record, default=str),
        file=sys.__stdout__,
        flush=True,
    )
