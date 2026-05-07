from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppSettings, WatchlistItem
from app.schemas import WatchlistChartRead, WatchlistCreate, WatchlistRead, WatchlistUpdate
from app.security import require_admin
from app.services.alpaca_client import AlpacaClient
from app.services.settings_lock import apply_locked_settings

router = APIRouter(prefix="/watchlist", tags=["watchlist"], dependencies=[Depends(require_admin)])

CHART_RANGES = {
    "2H": {"timeframe": "1Min", "delta": timedelta(hours=2), "limit": 180},
    "1D": {"timeframe": "5Min", "delta": timedelta(days=1), "limit": 390},
    "5D": {"timeframe": "15Min", "delta": timedelta(days=7), "limit": 500},
    "1M": {"timeframe": "1Hour", "delta": timedelta(days=35), "limit": 500},
    "3M": {"timeframe": "1Day", "delta": timedelta(days=120), "limit": 500},
    "6M": {"timeframe": "1Day", "delta": timedelta(days=220), "limit": 500},
    "1Y": {"timeframe": "1Day", "delta": timedelta(days=370), "limit": 500},
}


def _settings(db: Session) -> AppSettings:
    settings = db.scalar(select(AppSettings).order_by(AppSettings.id))
    return apply_locked_settings(settings or AppSettings())


@router.get("", response_model=list[WatchlistRead])
def list_watchlist(db: Session = Depends(get_db)) -> list[WatchlistItem]:
    return list(db.scalars(select(WatchlistItem).order_by(WatchlistItem.ticker)))


@router.get("/{ticker}/bars", response_model=WatchlistChartRead)
async def watchlist_chart_bars(ticker: str, range: str = "1D", db: Session = Depends(get_db)) -> dict:
    ticker = ticker.upper()
    range_key = range.upper()
    chart_range = CHART_RANGES.get(range_key)
    if chart_range is None:
        supported = ", ".join(CHART_RANGES)
        raise HTTPException(status_code=400, detail=f"Unsupported range. Choose one of: {supported}")

    exists = db.scalar(select(WatchlistItem.id).where(WatchlistItem.ticker == ticker).limit(1))
    if exists is None:
        raise HTTPException(status_code=404, detail="Ticker is not in your watchlist")

    settings = _settings(db)
    client = AlpacaClient()
    start = datetime.now(timezone.utc) - chart_range["delta"]
    try:
        bars = await client.fetch_stock_bars(ticker, timeframe=chart_range["timeframe"], limit=chart_range["limit"], feed=settings.alpaca_feed, start=start)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text or "Market data request failed"
        raise HTTPException(status_code=exc.response.status_code, detail=detail) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Market data request failed: {exc}") from exc

    return {
        "ticker": ticker,
        "range": range_key,
        "timeframe": chart_range["timeframe"],
        "bars": [
            {
                "time": bar["timestamp"],
                "open": bar["open"],
                "high": bar["high"],
                "low": bar["low"],
                "close": bar["close"],
                "volume": bar["volume"],
            }
            for bar in bars
        ],
    }


@router.post("", response_model=WatchlistRead)
def create_watchlist_item(payload: WatchlistCreate, db: Session = Depends(get_db)) -> WatchlistItem:
    item = WatchlistItem(**payload.model_dump())
    item.ticker = item.ticker.upper()
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{item_id}", response_model=WatchlistRead)
def update_watchlist_item(item_id: int, payload: WatchlistUpdate, db: Session = Depends(get_db)) -> WatchlistItem:
    item = db.get(WatchlistItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value.upper() if key == "ticker" and value else value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}")
def delete_watchlist_item(item_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    item = db.get(WatchlistItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}
