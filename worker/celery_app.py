import os
from urllib.parse import quote

from celery import Celery


redis_host = os.getenv("REDIS_HOST", "redis")
redis_port = int(os.getenv("REDIS_PORT", "6379"))
redis_password = quote(os.environ["REDIS_PASSWORD"], safe="")

broker_url = (
    f"redis://:{redis_password}@{redis_host}:{redis_port}/0"
)

celery_app = Celery(
    "securestream",
    broker=broker_url,
    include=["worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_transport_options={
        "visibility_timeout": 600,
    },
    task_default_queue="generation",
    enable_utc=True,
    timezone="UTC",
)
