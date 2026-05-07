from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import desc, select

from app.api import settings, signals, strategies, watchlist, worker
from app.config import get_settings
from app.database import SessionLocal
from app.models import AlertLog, Signal, WatchlistItem
from app.security import require_admin
from app.services.scheduler import start_scheduler, stop_scheduler
from app.services.seed import ensure_defaults
from app.services import worker_runner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        with SessionLocal() as db:
            ensure_defaults(db)
    except Exception:
        logging.getLogger(__name__).warning("Skipping startup seed; run migrations first if tables are missing.", exc_info=True)
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="Personal Market Alert App", version="0.1.0", lifespan=lifespan)
settings_obj = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings_obj.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(settings.router)
app.include_router(watchlist.router)
app.include_router(strategies.router)
app.include_router(signals.router)
app.include_router(worker.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/dashboard-summary", dependencies=[Depends(require_admin)])
def dashboard_summary() -> dict:
    with SessionLocal() as db:
        latest_signals = list(db.scalars(select(Signal).order_by(desc(Signal.created_at)).limit(5)))
        watch_count = db.scalar(select(WatchlistItem.id).where(WatchlistItem.active.is_(True)).limit(1)) is not None
        latest_alert = db.scalar(select(AlertLog).order_by(desc(AlertLog.sent_at)).limit(1))
        return {
            "latest_run": worker_runner.LAST_RUN.isoformat() if worker_runner.LAST_RUN else None,
            "has_active_watchlist": watch_count,
            "latest_alert_status": latest_alert.status if latest_alert else None,
            "latest_signals": [
                {"id": s.id, "ticker": s.ticker, "signal_type": s.signal_type, "confidence": s.confidence, "price": str(s.price), "created_at": s.created_at.isoformat()}
                for s in latest_signals
            ],
        }


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(frontend_dir / "index.html")


@app.get("/{path:path}")
def spa(path: str) -> FileResponse:
    return FileResponse(frontend_dir / "index.html")

