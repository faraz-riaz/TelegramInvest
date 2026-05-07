from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.services.indicators import calculate_indicators


def test_calculate_indicators_outputs_latest_core_values() -> None:
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    candles = []
    for i in range(60):
        close = Decimal("100") + Decimal(i)
        candles.append(
            {
                "ticker": "SNDK",
                "timeframe": "5Min",
                "timestamp": start + timedelta(minutes=5 * i),
                "open": close - Decimal("1"),
                "high": close + Decimal("2"),
                "low": close - Decimal("2"),
                "close": close,
                "volume": Decimal("1000") + Decimal(i * 10),
            }
        )

    rows = calculate_indicators(candles)
    latest = rows[-1]

    assert len(rows) == 60
    assert latest["sma_20"] is not None
    assert latest["sma_50"] is not None
    assert latest["ema_20"] is not None
    assert latest["rsi_14"] is not None
    assert latest["macd_hist"] is not None
    assert latest["volume_ratio"] is not None
    assert latest["high_20"] == Decimal("161.000000")
    assert latest["low_20"] == Decimal("138.000000")
