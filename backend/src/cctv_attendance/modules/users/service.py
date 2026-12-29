from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cctv_attendance.core.security import hash_password
from cctv_attendance.modules.audit.service import log_event
from cctv_attendance.modules.users.models import Role, User
from cctv_attendance.modules.users.schemas import UserCreate, UserRoleUpdate


def list_users(db: Session) -> list[User]:
    return list(db.execute(select(User).order_by(User.created_at.asc())).scalars().all())


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.execute(
        select(User).where(User.email == email.strip().lower())
    ).scalar_one_or_none()


def get_user_by_id(db: Session, user_id: str) -> User | None:
    return db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()


def create_user(db: Session, data: UserCreate, actor_user_id: str | None = None) -> User:
    if get_user_by_email(db, data.email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_event(
        db,
        actor_user_id=actor_user_id,
        action="user.create",
        resource_type="user",
        resource_id=user.id,
        details=f"email={user.email} role={user.role.value}",
    )
    return user


def update_user_role(
    db: Session,
    user_id: str,
    payload: UserRoleUpdate,
    actor: User,
) -> User:
    target = get_user_by_id(db, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target.id == actor.id and (payload.role != Role.ADMIN or payload.is_active is False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot remove their own ADMIN role or deactivate themselves.",
        )

    target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active
    db.flush()
    log_event(
        db,
        actor_user_id=actor.id,
        action="user.update_role",
        resource_type="user",
        resource_id=target.id,
        details=f"role={target.role.value} is_active={target.is_active}",
    )
    return target


def seed_admin_if_missing(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str,
) -> User:
    existing = get_user_by_email(db, email)
    if existing is not None:
        return existing
    return create_user(
        db,
        UserCreate(email=email, password=password, full_name=full_name, role=Role.ADMIN),
        actor_user_id=None,
    )
