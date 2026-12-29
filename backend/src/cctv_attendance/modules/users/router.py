from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from cctv_attendance.core.database import get_db
from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.users.models import Role, User
from cctv_attendance.modules.users.schemas import UserCreate, UserResponse, UserRoleUpdate
from cctv_attendance.modules.users.service import create_user, list_users, update_user_role

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
def get_users(
    _admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    return [UserResponse.model_validate(u) for u in list_users(db)]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_new_user(
    payload: UserCreate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    return UserResponse.model_validate(create_user(db, payload, actor_user_id=admin.id))


@router.patch("/{user_id}", response_model=UserResponse)
def patch_user(
    user_id: str,
    payload: UserRoleUpdate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    return UserResponse.model_validate(update_user_role(db, user_id, payload, admin))
