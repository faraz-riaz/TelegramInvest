from __future__ import annotations

from decimal import Decimal
from typing import Any


def d(value: Any) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def price_crosses_above_level(current: dict[str, Any], previous: dict[str, Any] | None, level: Any) -> bool:
    return previous is not None and d(previous.get("close")) is not None and d(current.get("close")) is not None and d(previous["close"]) <= d(level) < d(current["close"])


def price_crosses_below_level(current: dict[str, Any], previous: dict[str, Any] | None, level: Any) -> bool:
    return previous is not None and d(previous.get("close")) is not None and d(current.get("close")) is not None and d(previous["close"]) >= d(level) > d(current["close"])


def close_above_level(current: dict[str, Any], level: Any) -> bool:
    return d(current.get("close")) is not None and d(current["close"]) > d(level)


def close_below_level(current: dict[str, Any], level: Any) -> bool:
    return d(current.get("close")) is not None and d(current["close"]) < d(level)


def breakout_above_resistance(current: dict[str, Any], resistance: Any | None = None) -> bool:
    level = d(resistance) if resistance is not None else d(current.get("high_20"))
    return level is not None and d(current.get("close")) is not None and d(current["close"]) > level


def breakdown_below_support(current: dict[str, Any], support: Any | None = None) -> bool:
    level = d(support) if support is not None else d(current.get("low_20"))
    return level is not None and d(current.get("close")) is not None and d(current["close"]) < level


def support_touch(current: dict[str, Any], support: Any, tolerance: Any = "0.005") -> bool:
    low = d(current.get("low"))
    level = d(support)
    return low is not None and abs(low - level) / level <= d(tolerance)


def support_bounce(current: dict[str, Any], support: Any) -> bool:
    return support_touch(current, support) and d(current.get("close")) is not None and d(current["close"]) > d(support)


def resistance_rejection(current: dict[str, Any], resistance: Any) -> bool:
    return d(current.get("high")) is not None and d(current.get("close")) is not None and d(current["high"]) >= d(resistance) and d(current["close"]) < d(resistance)


def volume_spike(current: dict[str, Any], multiplier: Any = "1.5") -> bool:
    return d(current.get("volume_ratio")) is not None and d(current["volume_ratio"]) >= d(multiplier)


def rsi_overbought(current: dict[str, Any], level: Any = 70) -> bool:
    return d(current.get("rsi_14")) is not None and d(current["rsi_14"]) >= d(level)


def rsi_oversold(current: dict[str, Any], level: Any = 30) -> bool:
    return d(current.get("rsi_14")) is not None and d(current["rsi_14"]) <= d(level)


def rsi_bullish(current: dict[str, Any], level: Any = 50) -> bool:
    return d(current.get("rsi_14")) is not None and d(current["rsi_14"]) > d(level)


def rsi_bearish(current: dict[str, Any], level: Any = 50) -> bool:
    return d(current.get("rsi_14")) is not None and d(current["rsi_14"]) < d(level)


def macd_bullish(current: dict[str, Any]) -> bool:
    return d(current.get("macd_hist")) is not None and d(current["macd_hist"]) > 0


def macd_bearish(current: dict[str, Any]) -> bool:
    return d(current.get("macd_hist")) is not None and d(current["macd_hist"]) < 0


def macd_bullish_cross(current: dict[str, Any], previous: dict[str, Any] | None) -> bool:
    return previous is not None and d(previous.get("macd_hist")) is not None and d(current.get("macd_hist")) is not None and d(previous["macd_hist"]) <= 0 < d(current["macd_hist"])


def macd_bearish_cross(current: dict[str, Any], previous: dict[str, Any] | None) -> bool:
    return previous is not None and d(previous.get("macd_hist")) is not None and d(current.get("macd_hist")) is not None and d(previous["macd_hist"]) >= 0 > d(current["macd_hist"])


def price_above_ema20(current: dict[str, Any]) -> bool:
    return d(current.get("close")) is not None and d(current.get("ema_20")) is not None and d(current["close"]) > d(current["ema_20"])


def price_below_ema20(current: dict[str, Any]) -> bool:
    return d(current.get("close")) is not None and d(current.get("ema_20")) is not None and d(current["close"]) < d(current["ema_20"])


def price_above_ema50(current: dict[str, Any]) -> bool:
    return d(current.get("close")) is not None and d(current.get("ema_50")) is not None and d(current["close"]) > d(current["ema_50"])


def price_below_ema50(current: dict[str, Any]) -> bool:
    return d(current.get("close")) is not None and d(current.get("ema_50")) is not None and d(current["close"]) < d(current["ema_50"])


def bollinger_upper_break(current: dict[str, Any]) -> bool:
    return d(current.get("close")) is not None and d(current.get("bb_upper")) is not None and d(current["close"]) > d(current["bb_upper"])


def bollinger_lower_break(current: dict[str, Any]) -> bool:
    return d(current.get("close")) is not None and d(current.get("bb_lower")) is not None and d(current["close"]) < d(current["bb_lower"])


def atr_expansion(current: dict[str, Any], previous: dict[str, Any] | None, multiplier: Any = "1.2") -> bool:
    return previous is not None and d(current.get("atr_14")) is not None and d(previous.get("atr_14")) is not None and d(current["atr_14"]) >= d(previous["atr_14"]) * d(multiplier)

