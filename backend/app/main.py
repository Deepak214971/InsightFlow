import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api import alerts, audit, auth, dashboard, discussions, github, projects, search
from app.config import settings
from app.core.middleware import RateLimitMiddleware, RequestIDMiddleware
from app.core.observability import MetricsMiddleware, setup_logging
from app.database import Base, engine
from app.seed import seed_demo_data

setup_logging(json_output=settings.log_json)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/api/docs")

app.add_middleware(MetricsMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)

if settings.cors_origins == "*":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(projects.router, prefix=prefix)
app.include_router(discussions.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
app.include_router(github.router, prefix=prefix)
app.include_router(search.router, prefix=prefix)
app.include_router(alerts.router, prefix=prefix)
app.include_router(audit.router, prefix=prefix)


def _migrate_schema() -> None:
    """Lightweight additive migrations for existing databases (no alembic)."""
    try:
        with engine.connect() as conn:
            if settings.database_url.startswith("sqlite"):
                cols = {row[1] for row in conn.execute(text("PRAGMA table_info(users)"))}
                if "google_id" not in cols:
                    conn.execute(text("ALTER TABLE users ADD COLUMN google_id VARCHAR(64)"))
                    conn.commit()
    except Exception:
        logging.getLogger(__name__).exception("schema migration failed")


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    _migrate_schema()
    seed_demo_data()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name}


@app.get("/health/live")
def health_live() -> dict:
    """Liveness: the process is up and serving."""
    return {"status": "alive"}


@app.get("/health/ready")
def health_ready() -> dict:
    """Readiness: dependencies (database) are reachable."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "ok"}
    except Exception as exc:  # pragma: no cover
        return {"status": "not_ready", "database": "error", "detail": str(exc)}


@app.get("/metrics")
def metrics():
    """Prometheus text-format metrics for scraping."""
    from starlette.responses import PlainTextResponse

    if not settings.metrics_enabled:
        return PlainTextResponse("", status_code=404)
    from app.core.observability import metrics as registry

    return PlainTextResponse(registry.render())
