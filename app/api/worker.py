from fastapi import APIRouter, Depends

from app.security import require_admin
from app.services.worker_runner import run_market_scan

router = APIRouter(prefix="/worker", tags=["worker"], dependencies=[Depends(require_admin)])


@router.post("/run-once")
async def run_once() -> dict:
    return await run_market_scan()


@router.post("/run-ticker/{ticker}")
async def run_ticker(ticker: str) -> dict:
    return await run_market_scan(ticker.upper())

