from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AppSettings, Strategy, StrategyRule, WatchlistItem
from app.services.settings_lock import apply_locked_settings


def ensure_defaults(db: Session) -> None:
    settings = get_settings()
    if db.scalar(select(AppSettings)) is None:
        db.add(apply_locked_settings(AppSettings(default_timeframe=settings.default_timeframe, alpaca_feed=settings.alpaca_feed)))

    if db.scalar(select(WatchlistItem).where(WatchlistItem.ticker == "SNDK")) is None:
        db.add(WatchlistItem(ticker="SNDK", exchange="NASDAQ", asset_type="stock", active=True))

    if db.scalar(select(Strategy).where(Strategy.name == "SNDK Breakout Momentum")) is None:
        strategy = Strategy(
            name="SNDK Breakout Momentum",
            description="Default example breakout, sell, risk, and watch strategy.",
            ticker_scope="SNDK",
            timeframe="5Min",
            active=True,
            min_confidence=70,
            cooldown_minutes=60,
        )
        strategy.rules = [
            StrategyRule(side="BUY", indicator="close", operator=">", value_json={"value": 1200}, weight=3, required=True),
            StrategyRule(side="BUY", indicator="volume_ratio", operator=">", value_json={"value": 1.5}, weight=3, required=True),
            StrategyRule(side="BUY", indicator="rsi_14", operator="between", value_json={"min": 55, "max": 75}, weight=1),
            StrategyRule(side="BUY", indicator="macd_hist", operator=">", value_json={"value": 0}, weight=1),
            StrategyRule(side="BUY", indicator="close", operator=">", value_json={"value": "ema_20"}, weight=1),
            StrategyRule(side="BUY", indicator="close", operator=">", value_json={"value": "ema_50"}, weight=1),
            StrategyRule(side="SELL", indicator="close", operator="<", value_json={"value": 1100}, weight=3, required=True),
            StrategyRule(side="SELL", indicator="rsi_14", operator="<", value_json={"value": 50}, weight=1),
            StrategyRule(side="SELL", indicator="macd_hist", operator="<", value_json={"value": 0}, weight=1),
            StrategyRule(side="SELL", indicator="close", operator="<", value_json={"value": "ema_20"}, weight=1),
            StrategyRule(side="RISK", indicator="close", operator="<", value_json={"value": 950}, weight=1, required=True),
            StrategyRule(side="WATCH", indicator="low", operator="<=", value_json={"value": 1100}, weight=2, required=True),
            StrategyRule(side="WATCH", indicator="close", operator=">", value_json={"value": 1110}, weight=2, required=True),
            StrategyRule(side="WATCH", indicator="close", operator=">", value_json={"value": "open"}, weight=1),
            StrategyRule(side="WATCH", indicator="volume_ratio", operator=">", value_json={"value": 1.2}, weight=1),
        ]
        db.add(strategy)
    db.commit()
