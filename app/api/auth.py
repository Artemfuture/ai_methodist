from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import Db
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.security import (
    check_unknown_password,
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(payload: RegisterRequest, session: Db):
    user = User(
        full_name=payload.full_name,
        email=str(payload.email),
        password_hash=hash_password(payload.password),
        role=payload.role,
        org_name=payload.org_name,
        is_admin=False,
    )
    session.add(user)
    try:
        # Rely on DB uniqueness, including concurrent registrations.
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if session.scalar(select(User.id).where(User.email == payload.email)):
            raise HTTPException(status_code=409, detail="Email already registered") from exc
        raise
    session.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, session: Db):
    user = session.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is None:
        check_unknown_password(payload.password)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    settings = request.app.state.settings
    return TokenResponse(
        access_token=create_access_token(user.id, settings),
        expires_in=settings.access_token_expire_seconds,
    )
