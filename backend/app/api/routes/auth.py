from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenPair,
    UserPublic,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: Annotated[Session, Depends(get_db)]) -> UserPublic:
    # The route only adapts HTTP input/output. Registration rules live in AuthService
    # so they can be reused by tests and future admin/user flows.
    return AuthService(db).register(payload)


@router.post("/login", response_model=TokenPair, status_code=status.HTTP_200_OK)
async def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenPair:
    # Login returns JWT tokens that the Vue frontend will attach to protected requests.
    return AuthService(db).login(payload)


@router.post("/refresh", response_model=TokenPair, status_code=status.HTTP_200_OK)
async def refresh_token(
    payload: RefreshTokenRequest,
    db: Annotated[Session, Depends(get_db)],
) -> TokenPair:
    # Only refresh tokens can be exchanged here; access tokens are rejected by type.
    return AuthService(db).refresh(payload)
