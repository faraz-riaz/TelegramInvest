from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AppSettings(Base, TimestampMixin):
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    telegram_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    alerts_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    watch_alerts_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    default_timeframe: Mapped[str] = mapped_column(String(16), default="5Min")
    market_data_source: Mapped[str] = mapped_column(String(32), default="alpaca")
    alpaca_feed: Mapped[str] = mapped_column(String(16), default="iex")


class WatchlistItem(Base, TimestampMixin):
    __tablename__ = "watchlist"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    exchange: Mapped[str | None] = mapped_column(String(32), nullable=True)
    asset_type: Mapped[str] = mapped_column(String(32), default="stock")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Strategy(Base, TimestampMixin):
    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    ticker_scope: Mapped[str | None] = mapped_column(String(16), nullable=True)
    timeframe: Mapped[str] = mapped_column(String(16), default="5Min")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    min_confidence: Mapped[int] = mapped_column(Integer, default=70)
    cooldown_minutes: Mapped[int] = mapped_column(Integer, default=60)
    rules: Mapped[list["StrategyRule"]] = relationship(back_populates="strategy", cascade="all, delete-orphan")


class StrategyRule(Base, TimestampMixin):
    __tablename__ = "strategy_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id", ondelete="CASCADE"), index=True)
    side: Mapped[str] = mapped_column(String(16))
    indicator: Mapped[str] = mapped_column(String(64))
    operator: Mapped[str] = mapped_column(String(32))
    value_json: Mapped[dict] = mapped_column(JSONB, default=dict)
    weight: Mapped[int] = mapped_column(Integer, default=1)
    required: Mapped[bool] = mapped_column(Boolean, default=False)
    timeframe: Mapped[str | None] = mapped_column(String(16), nullable=True)
    strategy: Mapped[Strategy] = relationship(back_populates="rules")


class Candle(Base):
    __tablename__ = "candles"
    __table_args__ = (UniqueConstraint("ticker", "timeframe", "timestamp", name="uq_candle_ticker_timeframe_timestamp"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), index=True)
    timeframe: Mapped[str] = mapped_column(String(16), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    open: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    high: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    low: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    close: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    volume: Mapped[Decimal] = mapped_column(Numeric(20, 4))
    source: Mapped[str] = mapped_column(String(32))


class IndicatorValue(Base):
    __tablename__ = "indicator_values"
    __table_args__ = (UniqueConstraint("ticker", "timeframe", "timestamp", name="uq_indicator_ticker_timeframe_timestamp"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), index=True)
    timeframe: Mapped[str] = mapped_column(String(16), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    sma_20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    sma_50: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    ema_20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    ema_50: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    rsi_14: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    macd: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    macd_signal: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    macd_hist: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    bb_upper: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    bb_middle: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    bb_lower: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    atr_14: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    volume_avg_20: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    volume_ratio: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    high_20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    low_20: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker: Mapped[str] = mapped_column(String(16), index=True)
    strategy_id: Mapped[int | None] = mapped_column(ForeignKey("strategies.id", ondelete="SET NULL"), nullable=True)
    signal_type: Mapped[str] = mapped_column(String(16), index=True)
    confidence: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    timeframe: Mapped[str] = mapped_column(String(16))
    candle_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    reason_json: Mapped[list] = mapped_column(JSONB, default=list)
    failed_rules_json: Mapped[list] = mapped_column(JSONB, default=list)
    invalidation: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_to_telegram: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class AlertLog(Base):
    __tablename__ = "alert_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    signal_id: Mapped[int | None] = mapped_column(ForeignKey("signals.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(16), index=True)
    message: Mapped[str] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

