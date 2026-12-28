"""Authentication / RBAC dependencies.

Roles: Administrator (full), Analyst (read/write), Viewer (read-only,
plus profile and assistant chat).
"""
from __future__ import annotations

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.database.session import get_db
from app.models.models import User

ADMIN, ANALYST, VIEWER = "Administrator", "Analyst", "Viewer"


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    try:
        payload = decode_token(header[7:].strip(), expected_type="access")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    user = db.get(User, int(payload.get("sub", 0)))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


def require_role(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role_name not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Requires role: {' or '.join(roles)} (you are {user.role_name})")
        return user

    return dependency


require_write = require_role(ADMIN, ANALYST)   # Viewer is read-only
require_admin = require_role(ADMIN)
