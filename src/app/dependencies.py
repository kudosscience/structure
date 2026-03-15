from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, User
from app.security import token_hash


class RequestContext:
    def __init__(self, tenant_id: str, user_id: str | None = None, device_id: str | None = None):
        self.tenant_id = tenant_id
        self.user_id = user_id
        self.device_id = device_id


def get_user_context(
    db: Session = Depends(get_db),
    x_tenant_id: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
) -> RequestContext:
    if not x_tenant_id or not x_user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing user headers")

    user = db.get(User, x_user_id)
    if not user or user.tenant_id != x_tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid user context")

    return RequestContext(tenant_id=x_tenant_id, user_id=x_user_id)


def get_device_context(
    db: Session = Depends(get_db),
    x_device_id: str | None = Header(default=None),
    x_device_token: str | None = Header(default=None),
) -> RequestContext:
    if not x_device_id or not x_device_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing device headers")

    device = db.get(Device, x_device_id)
    if not device or device.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unknown or revoked device")

    if token_hash(x_device_token) != device.token_hash:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid device token")

    return RequestContext(tenant_id=device.tenant_id, device_id=device.id)
