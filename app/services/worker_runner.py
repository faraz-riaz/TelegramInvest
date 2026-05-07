from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.database import SessionLocal
from app.models import AlertLog, AppSettings, Candle, IndicatorValue, Signal, Strategy, WatchlistItem
from app.services.alpaca_client import AlpacaClient
from app.services.indicators import calculate_indicators
from app.services.settings_lock import apply_locked_settings
from app.services.strategy_engine import evaluate_strategy
from app.services.telegram import format_signal_message, send_telegram_message

logger = logging.getLogger(__name__)
LAST_RUN: datetime | None = None


def _settings(db: Session) -> AppSettings:
    settings = db.scalar(select(AppSettings).order_by(AppSettings.id))
    if settings is None:
        settings = AppSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return apply_locked_settings(settings)


def _upsert_candles(db: Session, bars: list[dict[str, Any]]) -> None:
    if not bars:
        return
    stmt = insert(Candle).values(bars)
    update_cols = {c.name: getattr(stmt.excluded, c.name) for c in Candle.__table__.columns if c.name not in {"id"}}
    db.execute(stmt.on_conflict_do_update(index_elements=["ticker", "timeframe", "timestamp"], set_=update_cols))


def _upsert_indicators(db: Session, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    stmt = insert(IndicatorValue).values(rows)
    update_cols = {c.name: getattr(stmt.excluded, c.name) for c in IndicatorValue.__table__.columns if c.name not in {"id", "created_at"}}
    db.execute(stmt.on_conflict_do_update(index_elements=["ticker", "timeframe", "timestamp"], set_=update_cols))


def _candle_dict(candle: Candle) -> dict[str, Any]:
    return {
        "ticker": candle.ticker,
        "timeframe": candle.timeframe,
        "timestamp": candle.timestamp,
        "open": candle.open,
        "high": candle.high,
        "low": candle.low,
        "close": candle.close,
        "volume": candle.volume,
    }


def _indicator_dict(value: IndicatorValue | None) -> dict[str, Any]:
    if value is None:
        return {}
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
    return {field: getattr(value, field) for field in fields}


def _matching_strategies(db: Session, ticker: str, timeframe: str) -> list[Strategy]:
    return list(
        db.scalars(
            select(Strategy)
            .options(selectinload(Strategy.rules))
            .where(Strategy.active.is_(True), Strategy.timeframe == timeframe)
            .where((Strategy.ticker_scope.is_(None)) | (Strategy.ticker_scope == "ALL") | (Strategy.ticker_scope == ticker))
        )
    )


def _in_cooldown(db: Session, strategy: Strategy, ticker: str, signal_type: str) -> bool:
    since = datetime.now(timezone.utc) - timedelta(minutes=strategy.cooldown_minutes)
    return (
        db.scalar(
            select(Signal.id)
            .where(Signal.strategy_id == strategy.id, Signal.ticker == ticker, Signal.signal_type == signal_type, Signal.sent_to_telegram.is_(True), Signal.created_at >= since)
            .limit(1)
        )
        is not None
    )


async def run_market_scan(ticker_override: str | None = None) -> dict[str, Any]:
    global LAST_RUN
    logger.info("market scan started")
    db = SessionLocal()
    summary = {"tickers": 0, "signals": 0, "alerts_sent": 0, "errors": []}
    try:
        settings = _settings(db)
        timeframe = settings.default_timeframe or "5Min"
        query = select(WatchlistItem).where(WatchlistItem.active.is_(True))
        if ticker_override:
            query = query.where(WatchlistItem.ticker == ticker_override.upper())
        watchlist = list(db.scalars(query))
        client = AlpacaClient()

        for item in watchlist:
            summary["tickers"] += 1
            try:
                bars = await client.fetch_stock_bars(item.ticker, timeframe=timeframe, feed=settings.alpaca_feed)
                _upsert_candles(db, bars)
                db.commit()

                candles = list(db.scalars(select(Candle).where(Candle.ticker == item.ticker, Candle.timeframe == timeframe).order_by(desc(Candle.timestamp)).limit(260)))
                candles = list(reversed(candles))
                indicator_rows = calculate_indicators([_candle_dict(c) for c in candles])
                _upsert_indicators(db, indicator_rows)
                db.commit()
                if not candles:
                    continue

                latest = candles[-1]
                previous = candles[-2] if len(candles) > 1 else None
                latest_ind = db.scalar(select(IndicatorValue).where(IndicatorValue.ticker == item.ticker, IndicatorValue.timeframe == timeframe, IndicatorValue.timestamp == latest.timestamp))
                previous_ind = (
                    db.scalar(select(IndicatorValue).where(IndicatorValue.ticker == item.ticker, IndicatorValue.timeframe == timeframe, IndicatorValue.timestamp == previous.timestamp))
                    if previous
                    else None
                )
                snapshot = {
                    **_candle_dict(latest),
                    **_indicator_dict(latest_ind),
                    "previous_high": previous.high if previous else None,
                    "previous_low": previous.low if previous else None,
                    "previous_close": previous.close if previous else None,
                    "previous_atr_14": previous_ind.atr_14 if previous_ind else None,
                    "previous_macd_hist": previous_ind.macd_hist if previous_ind else None,
                }

                for strategy in _matching_strategies(db, item.ticker, timeframe):
                    result = evaluate_strategy(strategy, snapshot)
                    if result.signal_type == "NO_SIGNAL":
                        continue
                    signal = Signal(
                        ticker=item.ticker,
                        strategy_id=strategy.id,
                        signal_type=result.signal_type,
                        confidence=result.confidence,
                        price=Decimal(str(latest.close)),
                        timeframe=timeframe,
                        candle_timestamp=latest.timestamp,
                        reason_json=result.reasons,
                        failed_rules_json=result.failed_rules,
                        invalidation=result.invalidation,
                        sent_to_telegram=False,
                    )
                    db.add(signal)
                    db.flush()
                    summary["signals"] += 1

                    should_send_type = result.signal_type in {"BUY", "SELL", "RISK"} or (result.signal_type == "WATCH" and settings.watch_alerts_enabled)
                    if not settings.alerts_enabled or not settings.telegram_enabled or not settings.telegram_chat_id or not should_send_type:
                        db.add(AlertLog(signal_id=signal.id, status="SKIPPED", message="Telegram skipped by settings or signal type"))
                    elif _in_cooldown(db, strategy, item.ticker, result.signal_type):
                        db.add(AlertLog(signal_id=signal.id, status="SKIPPED", message="Telegram skipped by cooldown"))
                    else:
                        message = format_signal_message(signal, strategy)
                        try:
                            await send_telegram_message(settings.telegram_chat_id, message)
                            signal.sent_to_telegram = True
                            summary["alerts_sent"] += 1
                            db.add(AlertLog(signal_id=signal.id, status="SENT", message=message))
                        except Exception as exc:
                            db.add(AlertLog(signal_id=signal.id, status="FAILED", message=message, error_message=str(exc)))
                    db.commit()
            except Exception as exc:
                db.rollback()
                message = f"{item.ticker}: {exc}"
                logger.exception("market scan ticker failed: %s", message)
                summary["errors"].append(message)
                db.add(AlertLog(status="FAILED", message=f"Worker failed for {item.ticker}", error_message=str(exc)))
                db.commit()

        LAST_RUN = datetime.now(timezone.utc)
        logger.info("market scan finished: %s", summary)
        return summary
    finally:
        db.close()
