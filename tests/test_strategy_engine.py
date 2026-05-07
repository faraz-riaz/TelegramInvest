from app.models import Strategy, StrategyRule
from app.services.strategy_engine import evaluate_strategy


def rule(side: str, indicator: str, operator: str, value: object, weight: int = 1, required: bool = False) -> StrategyRule:
    return StrategyRule(side=side, indicator=indicator, operator=operator, value_json=value if isinstance(value, dict) else {"value": value}, weight=weight, required=required)


def test_required_rule_failure_blocks_signal() -> None:
    strategy = Strategy(name="Test", min_confidence=50, cooldown_minutes=60, timeframe="5Min")
    strategy.rules = [
        rule("BUY", "close", ">", 1200, weight=3, required=True),
        rule("BUY", "volume_ratio", ">", 1.5, weight=1),
    ]

    result = evaluate_strategy(strategy, {"close": 1199, "volume_ratio": 2})

    assert result.signal_type == "NO_SIGNAL"


def test_priority_prefers_risk_over_buy() -> None:
    strategy = Strategy(name="Test", min_confidence=50, cooldown_minutes=60, timeframe="5Min")
    strategy.rules = [
        rule("RISK", "close", "<", 950, weight=1, required=True),
        rule("BUY", "volume_ratio", ">", 1.5, weight=1, required=True),
    ]

    result = evaluate_strategy(strategy, {"close": 900, "volume_ratio": 2})

    assert result.signal_type == "RISK"
    assert result.confidence == 100


def test_metric_to_metric_comparison() -> None:
    strategy = Strategy(name="Test", min_confidence=50, cooldown_minutes=60, timeframe="5Min")
    strategy.rules = [rule("BUY", "close", ">", "ema_20", weight=1, required=True)]

    result = evaluate_strategy(strategy, {"close": 125, "ema_20": 120})

    assert result.signal_type == "BUY"


def test_pattern_rule_evaluates_detector() -> None:
    strategy = Strategy(name="Test", min_confidence=50, cooldown_minutes=60, timeframe="5Min")
    strategy.rules = [rule("BUY", "price_crosses_above_level", "is_true", {"level": 120}, weight=1, required=True)]

    result = evaluate_strategy(strategy, {"close": 121, "previous_close": 119})

    assert result.signal_type == "BUY"


def test_no_value_pattern_rule() -> None:
    strategy = Strategy(name="Test", min_confidence=50, cooldown_minutes=60, timeframe="5Min")
    strategy.rules = [rule("BUY", "macd_bullish", "is_true", {}, weight=1, required=True)]

    result = evaluate_strategy(strategy, {"macd_hist": "0.4"})

    assert result.signal_type == "BUY"
