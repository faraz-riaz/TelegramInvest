from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppSettings
from app.schemas import SettingsRead, SettingsUpdate
from app.security import require_admin
from app.config import get_settings
from app.services.settings_lock import apply_locked_settings
from app.services.telegram import test_telegram

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_admin)])


def get_or_create_settings(db: Session) -> AppSettings:
    settings = db.scalar(select(AppSettings).order_by(AppSettings.id))
    if settings is None:
        settings = AppSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return apply_locked_settings(settings)


@router.get("", response_model=SettingsRead)
def read_settings(db: Session = Depends(get_db)) -> AppSettings:
    return get_or_create_settings(db)


@router.put("", response_model=SettingsRead)
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)) -> AppSettings:
    settings = get_or_create_settings(db)
    for key, value in payload.model_dump().items():
        if key == "telegram_chat_id" and get_settings().telegram_chat_id.strip():
            continue
        setattr(settings, key, value)
    apply_locked_settings(settings)
    db.commit()
    db.refresh(settings)
    return apply_locked_settings(settings)


@router.post("/test-telegram")
async def send_test_telegram(db: Session = Depends(get_db)) -> dict[str, str]:
    settings = get_or_create_settings(db)
    if not settings.telegram_chat_id:
        raise HTTPException(status_code=400, detail="telegram_chat_id is required")
    await test_telegram(settings.telegram_chat_id)
    return {"status": "sent"}
