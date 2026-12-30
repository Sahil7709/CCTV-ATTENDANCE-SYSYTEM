import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from cctv_attendance.core.config import load_settings, validate_jwt_secret
from cctv_attendance.core.database import dispose_engine, init_db, session_scope
from cctv_attendance.core.logging_config import configure_logging
from cctv_attendance.modules.attendance.router import router as attendance_router
from cctv_attendance.modules.audit.router import router as audit_router
from cctv_attendance.modules.auth.router import router as auth_router
from cctv_attendance.modules.cameras.manager import camera_manager
from cctv_attendance.modules.cameras.router import router as cameras_router
from cctv_attendance.modules.employees.router import router as employees_router
from cctv_attendance.modules.health.router import router as health_router
from cctv_attendance.modules.leaves.router import router as leaves_router
from cctv_attendance.modules.users.router import router as users_router
from cctv_attendance.modules.users.service import seed_admin_if_missing

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = load_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        validate_jwt_secret(load_settings().jwt_secret_key)
        init_db()
        cfg = load_settings()
        if cfg.auto_seed_admin and cfg.seed_admin_email and cfg.seed_admin_password:
            with session_scope() as session:
                seed_admin_if_missing(
                    session,
                    email=cfg.seed_admin_email,
                    password=cfg.seed_admin_password,
                    full_name=cfg.seed_admin_name,
                )
            logger.info("Verified seed admin account (%s)", cfg.seed_admin_email)
        logger.info("CCTV Attendance API ready")
        yield
        camera_manager.stop_all()
        dispose_engine()
        logger.info("CCTV Attendance API shut down")

    app = FastAPI(title="CCTV Attendance API", version="1.0.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )

    prefix = "/api/v1"
    app.include_router(health_router, prefix=prefix)
    app.include_router(auth_router, prefix=prefix)
    app.include_router(users_router, prefix=prefix)
    app.include_router(employees_router, prefix=prefix)
    app.include_router(attendance_router, prefix=prefix)
    app.include_router(leaves_router, prefix=prefix)
    app.include_router(cameras_router, prefix=prefix)
    app.include_router(audit_router, prefix=prefix)

    return app


app = create_app()
