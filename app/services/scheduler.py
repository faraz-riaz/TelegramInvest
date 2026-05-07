from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import get_settings
from app.services.worker_runner import run_market_scan

scheduler = AsyncIOScheduler(timezone=get_settings().app_timezone)


def start_scheduler() -> None:
    if not scheduler.running:
        scheduler.add_job(run_market_scan, "interval", minutes=5, id="market_scan", replace_existing=True, max_instances=1)
        scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)

