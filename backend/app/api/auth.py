"""Auth endpoints. The Administrator is seeded from ADMIN_EMAIL/ADMIN_PASSWORD env
vars (see seed.py); the first registered user becomes Administrator
and later public registrations default to Viewer."""
from __future__ import annotations

import jwt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import (
    create_access_token, create_refresh_token, decode_token,
    hash_password, verify_password,
)
from app.database.session import ensure_roles, get_db
from app.models.models import Role, User
from app.schemas.schemas import (
    ChangePasswordIn, LoginIn, ProfilePatch, RefreshIn, RegisterIn,
)
from app.services.common import log_audit, user_out

router = APIRouter(prefix="/auth", tags=["auth"])


def _tokens(user: User) -> dict:
    return {"access_token": create_access_token(user.id, user.role_name),
            "refresh_token": create_refresh_token(user.id, user.role_name),
            "token_type": "bearer"}


@router.post("/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    ensure_roles()
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    is_first = db.query(User).count() == 0
    role_name = "Administrator" if is_first else "Viewer"
    role = db.query(Role).filter(Role.name == role_name).first()
    user = User(email=email, full_name=payload.full_name,
                hashed_password=hash_password(payload.password), role_id=role.id)
    db.add(user)
    db.flush()
    log_audit(db, user, "auth.register", f"role={role_name}")
    db.commit()
    db.refresh(user)
    return {"user": user_out(user), **_tokens(user)}


@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive")
    log_audit(db, user, "auth.login")
    db.commit()
    return {"user": user_out(user), **_tokens(user)}


@router.post("/refresh")
def refresh(payload: RefreshIn, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token, expected_type="refresh")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = db.get(User, int(claims.get("sub", 0)))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return _tokens(user)


@router.post("/logout")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_audit(db, user, "auth.logout")
    db.commit()
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)


@router.patch("/me")
def update_me(payload: ProfilePatch, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    if payload.full_name is not None:
        user.full_name = payload.full_name
    db.commit()
    db.refresh(user)
    return user_out(user)


@router.post("/change-password")
def change_password(payload: ChangePasswordIn, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.hashed_password = hash_password(payload.new_password)
    log_audit(db, user, "auth.change_password")
    db.commit()
    return {"ok": True}
