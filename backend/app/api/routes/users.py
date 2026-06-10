from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.auth import UserPublic

router = APIRouter()


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> UserPublic:
    # Protected user APIs should always use get_current_user so users cannot read
    # each other's data by passing arbitrary user IDs.
    return current_user
