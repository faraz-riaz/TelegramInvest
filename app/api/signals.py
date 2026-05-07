from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AlertLog, Signal
from app.schemas import AlertLogRead, SignalRead
from app.security import require_admin

router = APIRouter(tags=["signals"], dependencies=[Depends(require_admin)])


@router.get("/signals", response_model=list[SignalRead])
def list_signals(
    ticker: str | None = None,
    signal_type: str | None = Query(default=None, alias="type"),
    strategy_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[Signal]:
    query = select(Signal)
    if ticker:
        query = query.where(Signal.ticker == ticker.upper())
    if signal_type:
        query = query.where(Signal.signal_type == signal_type.upper())
    if strategy_id:
        query = query.where(Signal.strategy_id == strategy_id)
    return list(db.scalars(query.order_by(desc(Signal.created_at)).limit(250)))


@router.get("/signals/{signal_id}", response_model=SignalRead)
def get_signal(signal_id: int, db: Session = Depends(get_db)) -> Signal:
    signal = db.get(Signal, signal_id)
    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found")
    return signal


@router.get("/alert-logs", response_model=list[AlertLogRead])
def list_alert_logs(db: Session = Depends(get_db)) -> list[AlertLog]:
    return list(db.scalars(select(AlertLog).order_by(desc(AlertLog.sent_at)).limit(250)))

