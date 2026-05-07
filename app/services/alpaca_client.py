from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import httpx

from app.config import get_settings


class AlpacaClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.key = settings.alpaca_api_key
        self.secret = settings.alpaca_api_secret
        self.feed = settings.alpaca_feed
        self.base_url = "https://data.alpaca.markets/v2"

    async def fetch_stock_bars(
        self,
        ticker: str,
        timeframe: str = "5Min",
        limit: int = 300,
        feed: str | None = None,
        start: datetime | None = None,
    ) -> list[dict[str, Any]]:
        if not self.key or not self.secret:
            raise RuntimeError("Alpaca API credentials are not configured")
        start_value = start or (datetime.now(timezone.utc) - timedelta(days=10))
        params = {"timeframe": timeframe, "start": start_value.isoformat(), "limit": limit, "feed": feed or self.feed, "adjustment": "raw", "sort": "asc"}
        headers = {"APCA-API-KEY-ID": self.key, "APCA-API-SECRET-KEY": self.secret}
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(f"{self.base_url}/stocks/{ticker}/bars", params=params, headers=headers)
            response.raise_for_status()
        bars = response.json().get("bars", [])
        return [
            {
                "ticker": ticker.upper(),
                "timeframe": timeframe,
                "timestamp": datetime.fromisoformat(bar["t"].replace("Z", "+00:00")),
                "open": Decimal(str(bar["o"])),
                "high": Decimal(str(bar["h"])),
                "low": Decimal(str(bar["l"])),
                "close": Decimal(str(bar["c"])),
                "volume": Decimal(str(bar["v"])),
                "source": "alpaca",
            }
            for bar in bars
        ]
