from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SettingsBase(BaseModel):
    telegram_chat_id: str | None = None
    telegram_enabled: bool = False
    alerts_enabled: bool = True
    watch_alerts_enabled: bool = False
    default_timeframe: str = "5Min"
    market_data_source: str = "alpaca"
    alpaca_feed: str = "iex"


class SettingsRead(SettingsBase, ORMModel):
    id: int
    telegram_chat_id_locked: bool = False
    created_at: datetime
    updated_at: datetime


class SettingsUpdate(SettingsBase):
    pass


class WatchlistBase(BaseModel):
    ticker: str
    exchange: str | None = None
    asset_type: str = "stock"
    active: bool = True


class WatchlistCreate(WatchlistBase):
    pass


class WatchlistUpdate(BaseModel):
    ticker: str | None = None
    exchange: str | None = None
    asset_type: str | None = None
    active: bool | None = None


class WatchlistRead(WatchlistBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class ChartBar(BaseModel):
    time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


class WatchlistChartRead(BaseModel):
    ticker: str
    range: str
    timeframe: str
    bars: list[ChartBar]


class StrategyBase(BaseModel):
    name: str
    description: str | None = None
    ticker_scope: str | None = None
    timeframe: str = "5Min"
    active: bool = True
    min_confidence: int = 70
    cooldown_minutes: int = 60


class StrategyCreate(StrategyBase):
    pass


class StrategyUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    ticker_scope: str | None = None
    timeframe: str | None = None
    active: bool | None = None
    min_confidence: int | None = None
    cooldown_minutes: int | None = None


class StrategyRead(StrategyBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


SignalSide = Literal["BUY", "SELL", "WATCH", "RISK"]


class StrategyRuleBase(BaseModel):
    side: SignalSide
    indicator: str
    operator: str
    value_json: dict[str, Any] = Field(default_factory=dict)
    weight: int = 1
    required: bool = False
    timeframe: str | None = None


class StrategyRuleCreate(StrategyRuleBase):
    pass


class StrategyRuleUpdate(BaseModel):
    side: SignalSide | None = None
    indicator: str | None = None
    operator: str | None = None
    value_json: dict[str, Any] | None = None
    weight: int | None = None
    required: bool | None = None
    timeframe: str | None = None


class StrategyRuleRead(StrategyRuleBase, ORMModel):
    id: int
    strategy_id: int
    created_at: datetime
    updated_at: datetime


class StrategyDetail(StrategyRead):
    rules: list[StrategyRuleRead] = []


class SignalRead(ORMModel):
    id: int
    ticker: str
    strategy_id: int | None
    signal_type: str
    confidence: int
    price: Decimal
    timeframe: str
    candle_timestamp: datetime
    reason_json: list[Any]
    failed_rules_json: list[Any]
    invalidation: str | None
    sent_to_telegram: bool
    created_at: datetime


class AlertLogRead(ORMModel):
    id: int
    signal_id: int | None
    status: str
    message: str
    error_message: str | None
    sent_at: datetime
