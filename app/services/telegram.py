from __future__ import annotations

from decimal import Decimal
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.models import Signal, Strategy


def _money(value: Decimal) -> str:
    return f"${float(value):,.2f}"


def format_signal_message(signal: Signal, strategy: Strategy | None) -> str:
    headings = {
        "BUY": "BUY SIGNAL",
        "SELL": "SELL SIGNAL",
        "RISK": "RISK ALERT",
        "WATCH": "WATCH ALERT",
    }
    prefix = {"BUY": "🚨", "SELL": "⚠️", "RISK": "🛑", "WATCH": "👀"}.get(signal.signal_type, "🔔")
    lines = [
        f"{prefix} {headings.get(signal.signal_type, signal.signal_type)}",
        f"Ticker: {signal.ticker}",
        f"Strategy: {strategy.name if strategy else 'Unknown'}",
        f"Price: {_money(signal.price)}",
        f"Timeframe: {signal.timeframe}",
        f"Confidence: {signal.confidence}%",
        "",
        "Reasons:",
    ]
    for reason in signal.reason_json:
        actual = reason.get("actual")
        lines.append(f"- {reason.get('indicator')} {reason.get('operator')} {reason.get('expected')} (actual {actual})")
    if signal.invalidation:
        lines.extend(["", "Invalidation:", signal.invalidation])
    return "\n".join(lines)


@retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
async def send_telegram_message(chat_id: str, message: str) -> None:
    token = get_settings().telegram_bot_token
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": message})
        response.raise_for_status()

async def test_telegram(chat_id: str) -> None:
    await send_telegram_message(chat_id, "Market alert app Telegram test message.")
