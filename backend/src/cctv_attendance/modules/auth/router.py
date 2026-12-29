from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from cctv_attendance.core.config import load_settings
from cctv_attendance.core.database import get_db, session_scope
from cctv_attendance.core.security import (
    create_access_token,
    login_rate_limiter,
    verify_password,
)
from cctv_attendance.modules.audit.service import log_event
from cctv_attendance.modules.auth.dependencies import get_client_ip, get_current_user, require_roles
from cctv_attendance.modules.auth.schemas import LoginRequest, TokenResponse
from cctv_attendance.modules.users.models import Role, User
from cctv_attendance.modules.users.schemas import UserCreate, UserResponse
from cctv_attendance.modules.users.service import create_user, get_user_by_email

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    settings = load_settings()
    client_ip = get_client_ip(request)
    if not login_rate_limiter.allow(f"login:{client_ip}", settings.login_rate_limit_per_min):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait a minute and try again.",
        )

    user = get_user_by_email(db, payload.email)
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        # Commit in a separate scope so raising HTTPException(401) doesn't roll back the audit log.
        with session_scope() as audit_session:
            log_event(
                audit_session,
                action="auth.login_failed",
                resource_type="user",
                resource_id=None,
                details=f"email={payload.email.strip().lower()} ip={client_ip}",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_in = create_access_token(user.id, user.role.value, user.email)
    log_event(
        db,
        actor_user_id=user.id,
        action="auth.login_success",
        resource_type="user",
        resource_id=user.id,
        details=f"ip={client_ip}",
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserCreate,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    user = create_user(db, payload, actor_user_id=admin.id)
    return UserResponse.model_validate(user)
