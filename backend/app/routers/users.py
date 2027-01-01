"""Authenticated identity endpoints."""

from fastapi import APIRouter

from backend.app.dependencies import CurrentUser
from backend.app.schemas import CurrentUserResponse

router = APIRouter(prefix="/api/v1", tags=["identity"])


@router.get("/me", response_model=CurrentUserResponse)
def get_current_user(user: CurrentUser) -> CurrentUserResponse:
    return CurrentUserResponse(user_id=str(user.id), is_admin=user.is_admin)
