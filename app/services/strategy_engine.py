from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from app.models import Strategy, StrategyRule
from app.services import detectors

SIGNAL_PRIORITY = ["RISK", "SELL", "BUY", "WATCH"]
PATTERN_DETECTORS = {
    "price_crosses_above_level",
    "price_crosses_below_level",
    "close_above_level",
    "close_below_level",
    "breakout_above_resistance",
    "breakdown_below_support",
    "support_touch",
    "support_bounce",
    "resistance_rejection",
    "volume_spike",
    "rsi_overbought",
    "rsi_oversold",
    "rsi_bullish",
    "rsi_bearish",
    "macd_bullish",
    "macd_bearish",
    "macd_bullish_cross",
    "macd_bearish_cross",
    "price_above_ema20",
    "price_below_ema20",
    "price_above_ema50",
    "price_below_ema50",
    "bollinger_upper_break",
    "bollinger_lower_break",
    "atr_expansion",
}


@dataclass
class EvaluationResult:
    signal_type: str
    confidence: int
    reasons: list[dict[str, Any]]
    failed_rules: list[dict[str, Any]]
    invalidation: str | None = None


def _value(value_json: dict[str, Any]) -> Any:
    if "value" in value_json:
        return value_json["value"]
    if "level" in value_json:
        return value_json["level"]
    return value_json


def _decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except Exception:
        return None


def _get_metric(snapshot: dict[str, Any], indicator: str) -> Any:
    aliases = {"price": "close", "close_price": "close"}
    return snapshot.get(aliases.get(indicator, indicator))


def _resolve_expected(snapshot: dict[str, Any], expected: Any) -> Any:
    if isinstance(expected, str) and expected in snapshot:
        return snapshot[expected]
    return expected


def _compare(snapshot: dict[str, Any], actual: Any, operator: str, expected: Any) -> bool:
    op = operator.lower()
    expected = _resolve_expected(snapshot, expected)
    actual_d = _decimal(actual)
    expected_d = _decimal(expected) if not isinstance(expected, dict) else None
    if op in {">", "gt"}:
        return actual_d is not None and expected_d is not None and actual_d > expected_d
    if op in {">=", "gte"}:
        return actual_d is not None and expected_d is not None and actual_d >= expected_d
    if op in {"<", "lt"}:
        return actual_d is not None and expected_d is not None and actual_d < expected_d
    if op in {"<=", "lte"}:
        return actual_d is not None and expected_d is not None and actual_d <= expected_d
    if op in {"==", "eq"}:
        return str(actual) == str(expected)
    if op == "between":
        low = _decimal(expected.get("min"))
        high = _decimal(expected.get("max"))
        return actual_d is not None and low is not None and high is not None and low <= actual_d <= high
    if op == "crosses_above":
        prev = _decimal(expected.get("previous"))
        return prev is not None and actual_d is not None and expected_d is not None and prev <= expected_d < actual_d
    return False


def _previous_snapshot(snapshot: dict[str, Any]) -> dict[str, Any] | None:
    previous = {
        "close": snapshot.get("previous_close"),
        "high": snapshot.get("previous_high"),
        "low": snapshot.get("previous_low"),
        "atr_14": snapshot.get("previous_atr_14"),
        "macd_hist": snapshot.get("previous_macd_hist"),
    }
    return previous if any(value is not None for value in previous.values()) else None


def _evaluate_pattern(rule: StrategyRule, snapshot: dict[str, Any]) -> bool:
    fn = getattr(detectors, rule.indicator)
    values = rule.value_json or {}
    level = values.get("level", values.get("value"))
    current = snapshot
    previous = _previous_snapshot(snapshot)
    if rule.indicator in {"price_crosses_above_level", "price_crosses_below_level"}:
        return fn(current, previous, level)
    if rule.indicator in {"close_above_level", "close_below_level"}:
        return fn(current, level)
    if rule.indicator in {"breakout_above_resistance"}:
        return fn(current, values.get("resistance", level))
    if rule.indicator in {"breakdown_below_support"}:
        return fn(current, values.get("support", level))
    if rule.indicator in {"support_touch"}:
        return fn(current, values.get("support", level), values.get("tolerance", "0.005"))
    if rule.indicator in {"support_bounce"}:
        return fn(current, values.get("support", level))
    if rule.indicator in {"resistance_rejection"}:
        return fn(current, values.get("resistance", level))
    if rule.indicator in {"volume_spike"}:
        return fn(current, values.get("multiplier", level or "1.5"))
    if rule.indicator in {"rsi_overbought", "rsi_oversold", "rsi_bullish", "rsi_bearish"}:
        return fn(current, values.get("level", level))
    if rule.indicator in {"macd_bullish_cross", "macd_bearish_cross"}:
        return fn(current, previous)
    if rule.indicator == "atr_expansion":
        return fn(current, previous, values.get("multiplier", level or "1.2"))
    return fn(current)


def _label(rule: StrategyRule, passed: bool, actual: Any) -> dict[str, Any]:
    return {
        "rule_id": rule.id,
        "side": rule.side,
        "indicator": rule.indicator,
        "operator": rule.operator,
        "expected": rule.value_json,
        "actual": str(actual) if actual is not None else None,
        "weight": rule.weight,
        "required": rule.required,
        "passed": passed,
    }


def evaluate_strategy(strategy: Strategy, snapshot: dict[str, Any]) -> EvaluationResult:
    for side in SIGNAL_PRIORITY:
        rules = [rule for rule in strategy.rules if rule.side == side]
        if not rules:
            continue
        total_weight = sum(max(rule.weight, 0) for rule in rules) or 1
        passed_weight = 0
        reasons: list[dict[str, Any]] = []
        failed: list[dict[str, Any]] = []
        required_failed = False

        for rule in rules:
            if rule.indicator in PATTERN_DETECTORS:
                actual = "true/false"
                passed = _evaluate_pattern(rule, snapshot)
                if rule.operator.lower() in {"is_false", "false"}:
                    passed = not passed
            else:
                actual = _get_metric(snapshot, rule.indicator)
                passed = _compare(snapshot, actual, rule.operator, _value(rule.value_json))
            item = _label(rule, passed, actual)
            if passed:
                passed_weight += max(rule.weight, 0)
                reasons.append(item)
            else:
                failed.append(item)
                if rule.required:
                    required_failed = True

        confidence = round((passed_weight / total_weight) * 100)
        if not required_failed and confidence >= strategy.min_confidence:
            invalidation = _build_invalidation(side, reasons)
            return EvaluationResult(side, confidence, reasons, failed, invalidation)

    return EvaluationResult("NO_SIGNAL", 0, [], [])


def _build_invalidation(side: str, reasons: list[dict[str, Any]]) -> str | None:
    close_level = next((r for r in reasons if r["indicator"] == "close" and r["operator"] in {">", ">=", "gt", "gte"}), None)
    if side == "BUY" and close_level:
        return f"Close below {close_level['expected'].get('value')}"
    if side == "RISK":
        return "Close back above hard risk level"
    return None
