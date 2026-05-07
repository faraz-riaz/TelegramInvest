from app.config import get_settings
from app.models import AppSettings


def apply_locked_settings(settings: AppSettings) -> AppSettings:
    locked_chat_id = get_settings().telegram_chat_id.strip()
    settings.telegram_chat_id_locked = bool(locked_chat_id)  # type: ignore[attr-defined]
    if locked_chat_id:
        settings.telegram_chat_id = locked_chat_id
    return settings
