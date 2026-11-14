from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..demo.seed import create_demo_user
from ..models import User
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut, UserUpdate
from ..security import (
    auth_rate_limit,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/register", response_model=TokenOut, status_code=201, dependencies=[Depends(auth_rate_limit)])
def register(body: RegisterIn, db: Session = Depends(get_db)) -> TokenOut:
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Un compte existe déjà avec cette adresse.")
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        display_name=body.display_name,
        retention_days=get_settings().default_retention_days,
    )
    db.add(user)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id))


@router.post("/auth/login", response_model=TokenOut, dependencies=[Depends(auth_rate_limit)])
def login(body: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = db.scalar(select(User).where(User.email == body.email.lower(), User.is_demo.is_(False)))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Adresse ou mot de passe incorrect.")
    return TokenOut(access_token=create_access_token(user.id))


@router.post("/auth/demo", response_model=TokenOut, status_code=201, dependencies=[Depends(auth_rate_limit)])
def start_demo(db: Session = Depends(get_db)) -> TokenOut:
    if not get_settings().demo_enabled:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Le mode démonstration est désactivé.")
    user = create_demo_user(db)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
    data = body.model_dump(exclude_unset=True, exclude={"clear_retention"})
    for key, value in data.items():
        if value is not None:
            setattr(user, key, value)
    if body.clear_retention:
        user.retention_days = None
    db.commit()
    return user
