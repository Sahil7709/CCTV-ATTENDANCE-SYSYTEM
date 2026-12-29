"""Seed the initial ADMIN account from backend/.env (SEED_ADMIN_*)."""

import sys

from cctv_attendance.core.config import load_settings
from cctv_attendance.core.database import init_db, session_scope
from cctv_attendance.modules.users.service import seed_admin_if_missing


def main() -> int:
    settings = load_settings()
    if not settings.seed_admin_email or not settings.seed_admin_password:
        print("Set SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD in backend/.env first.")
        return 1
    init_db()
    with session_scope() as session:
        user = seed_admin_if_missing(
            session,
            email=settings.seed_admin_email,
            password=settings.seed_admin_password,
            full_name=settings.seed_admin_name,
        )
        print(f"Admin account ready: {user.email} (role={user.role.value})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
