"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-07
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("telegram_chat_id", sa.String(length=128), nullable=True),
        sa.Column("telegram_enabled", sa.Boolean(), nullable=False),
        sa.Column("alerts_enabled", sa.Boolean(), nullable=False),
        sa.Column("watch_alerts_enabled", sa.Boolean(), nullable=False),
        sa.Column("default_timeframe", sa.String(length=16), nullable=False),
        sa.Column("market_data_source", sa.String(length=32), nullable=False),
        sa.Column("alpaca_feed", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "watchlist",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("exchange", sa.String(length=32), nullable=True),
        sa.Column("asset_type", sa.String(length=32), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f("ix_watchlist_ticker"), "watchlist", ["ticker"], unique=True)
    op.create_table(
        "strategies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("ticker_scope", sa.String(length=16), nullable=True),
        sa.Column("timeframe", sa.String(length=16), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("min_confidence", sa.Integer(), nullable=False),
        sa.Column("cooldown_minutes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "strategy_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("side", sa.String(length=16), nullable=False),
        sa.Column("indicator", sa.String(length=64), nullable=False),
        sa.Column("operator", sa.String(length=32), nullable=False),
        sa.Column("value_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("weight", sa.Integer(), nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("timeframe", sa.String(length=16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f("ix_strategy_rules_strategy_id"), "strategy_rules", ["strategy_id"], unique=False)
    op.create_table(
        "candles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("timeframe", sa.String(length=16), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Numeric(18, 6), nullable=False),
        sa.Column("high", sa.Numeric(18, 6), nullable=False),
        sa.Column("low", sa.Numeric(18, 6), nullable=False),
        sa.Column("close", sa.Numeric(18, 6), nullable=False),
        sa.Column("volume", sa.Numeric(20, 4), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.UniqueConstraint("ticker", "timeframe", "timestamp", name="uq_candle_ticker_timeframe_timestamp"),
    )
    op.create_index(op.f("ix_candles_ticker"), "candles", ["ticker"], unique=False)
    op.create_index(op.f("ix_candles_timeframe"), "candles", ["timeframe"], unique=False)
    op.create_index(op.f("ix_candles_timestamp"), "candles", ["timestamp"], unique=False)
    op.create_table(
        "indicator_values",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("timeframe", sa.String(length=16), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sma_20", sa.Numeric(18, 6), nullable=True),
        sa.Column("sma_50", sa.Numeric(18, 6), nullable=True),
        sa.Column("ema_20", sa.Numeric(18, 6), nullable=True),
        sa.Column("ema_50", sa.Numeric(18, 6), nullable=True),
        sa.Column("rsi_14", sa.Numeric(18, 6), nullable=True),
        sa.Column("macd", sa.Numeric(18, 6), nullable=True),
        sa.Column("macd_signal", sa.Numeric(18, 6), nullable=True),
        sa.Column("macd_hist", sa.Numeric(18, 6), nullable=True),
        sa.Column("bb_upper", sa.Numeric(18, 6), nullable=True),
        sa.Column("bb_middle", sa.Numeric(18, 6), nullable=True),
        sa.Column("bb_lower", sa.Numeric(18, 6), nullable=True),
        sa.Column("atr_14", sa.Numeric(18, 6), nullable=True),
        sa.Column("volume_avg_20", sa.Numeric(20, 4), nullable=True),
        sa.Column("volume_ratio", sa.Numeric(18, 6), nullable=True),
        sa.Column("high_20", sa.Numeric(18, 6), nullable=True),
        sa.Column("low_20", sa.Numeric(18, 6), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("ticker", "timeframe", "timestamp", name="uq_indicator_ticker_timeframe_timestamp"),
    )
    op.create_index(op.f("ix_indicator_values_ticker"), "indicator_values", ["ticker"], unique=False)
    op.create_index(op.f("ix_indicator_values_timeframe"), "indicator_values", ["timeframe"], unique=False)
    op.create_index(op.f("ix_indicator_values_timestamp"), "indicator_values", ["timestamp"], unique=False)
    op.create_table(
        "signals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker", sa.String(length=16), nullable=False),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id", ondelete="SET NULL"), nullable=True),
        sa.Column("signal_type", sa.String(length=16), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(18, 6), nullable=False),
        sa.Column("timeframe", sa.String(length=16), nullable=False),
        sa.Column("candle_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("failed_rules_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("invalidation", sa.Text(), nullable=True),
        sa.Column("sent_to_telegram", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f("ix_signals_ticker"), "signals", ["ticker"], unique=False)
    op.create_index(op.f("ix_signals_signal_type"), "signals", ["signal_type"], unique=False)
    op.create_index(op.f("ix_signals_candle_timestamp"), "signals", ["candle_timestamp"], unique=False)
    op.create_index(op.f("ix_signals_created_at"), "signals", ["created_at"], unique=False)
    op.create_table(
        "alert_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("signal_id", sa.Integer(), sa.ForeignKey("signals.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(op.f("ix_alert_logs_status"), "alert_logs", ["status"], unique=False)
    op.create_index(op.f("ix_alert_logs_sent_at"), "alert_logs", ["sent_at"], unique=False)


def downgrade() -> None:
    op.drop_table("alert_logs")
    op.drop_table("signals")
    op.drop_table("indicator_values")
    op.drop_table("candles")
    op.drop_table("strategy_rules")
    op.drop_table("strategies")
    op.drop_table("watchlist")
    op.drop_table("settings")

