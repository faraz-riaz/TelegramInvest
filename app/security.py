from fastapi import Header, HTTPException, status

from app.config import get_settings


def require_admin(x_admin_password: str | None = Header(default=None)) -> None:
    if x_admin_password != get_settings().admin_password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin password")

