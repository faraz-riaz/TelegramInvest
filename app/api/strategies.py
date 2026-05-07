from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Strategy, StrategyRule
from app.schemas import StrategyCreate, StrategyDetail, StrategyRead, StrategyRuleCreate, StrategyRuleRead, StrategyRuleUpdate, StrategyUpdate
from app.security import require_admin

router = APIRouter(tags=["strategies"], dependencies=[Depends(require_admin)])


@router.get("/strategies", response_model=list[StrategyRead])
def list_strategies(db: Session = Depends(get_db)) -> list[Strategy]:
    return list(db.scalars(select(Strategy).order_by(Strategy.name)))


@router.post("/strategies", response_model=StrategyRead)
def create_strategy(payload: StrategyCreate, db: Session = Depends(get_db)) -> Strategy:
    strategy = Strategy(**payload.model_dump())
    if strategy.ticker_scope:
        strategy.ticker_scope = strategy.ticker_scope.upper()
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return strategy


@router.get("/strategies/{strategy_id}", response_model=StrategyDetail)
def get_strategy(strategy_id: int, db: Session = Depends(get_db)) -> Strategy:
    strategy = db.scalar(select(Strategy).options(selectinload(Strategy.rules)).where(Strategy.id == strategy_id))
    if strategy is None:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@router.put("/strategies/{strategy_id}", response_model=StrategyRead)
def update_strategy(strategy_id: int, payload: StrategyUpdate, db: Session = Depends(get_db)) -> Strategy:
    strategy = db.get(Strategy, strategy_id)
    if strategy is None:
        raise HTTPException(status_code=404, detail="Strategy not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(strategy, key, value.upper() if key == "ticker_scope" and value else value)
    db.commit()
    db.refresh(strategy)
    return strategy


@router.delete("/strategies/{strategy_id}")
def delete_strategy(strategy_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    strategy = db.get(Strategy, strategy_id)
    if strategy is None:
        raise HTTPException(status_code=404, detail="Strategy not found")
    db.delete(strategy)
    db.commit()
    return {"status": "deleted"}


@router.get("/strategies/{strategy_id}/rules", response_model=list[StrategyRuleRead])
def list_rules(strategy_id: int, db: Session = Depends(get_db)) -> list[StrategyRule]:
    return list(db.scalars(select(StrategyRule).where(StrategyRule.strategy_id == strategy_id).order_by(StrategyRule.side, StrategyRule.id)))


@router.post("/strategies/{strategy_id}/rules", response_model=StrategyRuleRead)
def create_rule(strategy_id: int, payload: StrategyRuleCreate, db: Session = Depends(get_db)) -> StrategyRule:
    if db.get(Strategy, strategy_id) is None:
        raise HTTPException(status_code=404, detail="Strategy not found")
    rule = StrategyRule(strategy_id=strategy_id, **payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.put("/strategy-rules/{rule_id}", response_model=StrategyRuleRead)
def update_rule(rule_id: int, payload: StrategyRuleUpdate, db: Session = Depends(get_db)) -> StrategyRule:
    rule = db.get(StrategyRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/strategy-rules/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    rule = db.get(StrategyRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    db.delete(rule)
    db.commit()
    return {"status": "deleted"}

