from pathlib import Path
from fastapi import FastAPI, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.routes.auth import router as auth_router


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Secure AI video generation simulation",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url=None,
    openapi_url=(
        "/openapi.json"
        if settings.app_env == "development"
        else None
    ),
)

app.include_router(auth_router)

from app.routes.jobs import router as jobs_router
app.include_router(jobs_router)

from app.routes.admin import router as admin_router
app.include_router(admin_router)

from app.observability import install_observability
install_observability(app)


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static",
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "location": error["loc"],
                    "type": error["type"],
                }
                for error in exc.errors()
            ]
        },
    )


@app.middleware("http")
async def secure_api_responses(request: Request, call_next):
    response = await call_next(request)

    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"

    return response


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/healthz")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "unavailable",
            },
        )
