from __future__ import annotations

from decimal import Decimal
from math import isnan
from typing import Any

import numpy as np
import pandas as pd


def _num(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        if pd.isna(value) or isnan(float(value)):
            return None
    except TypeError:
        return None
    return Decimal(str(round(float(value), 6)))


def calculate_indicators(candles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not candles:
        return []

    df = pd.DataFrame(candles).sort_values("timestamp").reset_index(drop=True)
    for column in ("open", "high", "low", "close", "volume"):
        df[column] = pd.to_numeric(df[column], errors="coerce")

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    df["sma_20"] = close.rolling(20).mean()
    df["sma_50"] = close.rolling(50).mean()
    df["ema_20"] = close.ewm(span=20, adjust=False).mean()
    df["ema_50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi_14"] = 100 - (100 / (1 + rs))
    df.loc[(loss == 0) & gain.notna(), "rsi_14"] = 100

    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    df["macd"] = ema_12 - ema_26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    df["bb_middle"] = df["sma_20"]
    bb_std = close.rolling(20).std()
    df["bb_upper"] = df["bb_middle"] + (2 * bb_std)
    df["bb_lower"] = df["bb_middle"] - (2 * bb_std)

    previous_close = close.shift(1)
    true_range = pd.concat(
        [(high - low), (high - previous_close).abs(), (low - previous_close).abs()],
        axis=1,
    ).max(axis=1)
    df["atr_14"] = true_range.rolling(14).mean()

    df["volume_avg_20"] = volume.rolling(20).mean()
    df["volume_ratio"] = volume / df["volume_avg_20"].replace(0, np.nan)
    df["high_20"] = high.rolling(20).max()
    df["low_20"] = low.rolling(20).min()

    records: list[dict[str, Any]] = []
    fields = [
        "sma_20",
        "sma_50",
        "ema_20",
        "ema_50",
        "rsi_14",
        "macd",
        "macd_signal",
        "macd_hist",
        "bb_upper",
        "bb_middle",
        "bb_lower",
        "atr_14",
        "volume_avg_20",
        "volume_ratio",
        "high_20",
        "low_20",
    ]
    for _, row in df.iterrows():
        records.append({"ticker": row["ticker"], "timeframe": row["timeframe"], "timestamp": row["timestamp"], **{f: _num(row[f]) for f in fields}})
    return records
