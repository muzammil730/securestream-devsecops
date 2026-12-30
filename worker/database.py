import os
from functools import lru_cache

from sqlalchemy import create_engine, URL


@lru_cache
def get_worker_engine():
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["DB_WORKER_USER"],
        password=os.environ["DB_WORKER_PASSWORD"],
        host=os.getenv("DB_HOST", "postgres"),
        port=5432,
        database=os.environ["POSTGRES_DB"],
    )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=1,
        echo=False,
        hide_parameters=True,
    )
