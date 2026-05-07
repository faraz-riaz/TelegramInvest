from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import WatchlistItem
from app.schemas import WatchlistCreate, WatchlistRead, WatchlistUpdate
from app.security import require_admin

router = APIRouter(prefix="/watchlist", tags=["watchlist"], dependencies=[Depends(require_admin)])


@router.get("", response_model=list[WatchlistRead])
def list_watchlist(db: Session = Depends(get_db)) -> list[WatchlistItem]:
    return list(db.scalars(select(WatchlistItem).order_by(WatchlistItem.ticker)))


@router.post("", response_model=WatchlistRead)
def create_watchlist_item(payload: WatchlistCreate, db: Session = Depends(get_db)) -> WatchlistItem:
    item = WatchlistItem(**payload.model_dump())
    item.ticker = item.ticker.upper()
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{item_id}", response_model=WatchlistRead)
def update_watchlist_item(item_id: int, payload: WatchlistUpdate, db: Session = Depends(get_db)) -> WatchlistItem:
    item = db.get(WatchlistItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value.upper() if key == "ticker" and value else value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}")
def delete_watchlist_item(item_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    item = db.get(WatchlistItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}

