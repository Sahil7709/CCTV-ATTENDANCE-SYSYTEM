import threading
from collections.abc import Generator, Iterator
from contextlib import contextmanager

from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from cctv_attendance.core.config import load_settings


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


_lock = threading.Lock()
_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def build_database_url() -> str | URL:
    settings = load_settings()
    if settings.database_url_override:
        return settings.database_url_override

    if not settings.db_password:
        raise RuntimeError(
            "Database is not configured. Set DATABASE_URL or DB_PASSWORD in backend/.env."
        )

    return URL.create(
        drivername="postgresql+psycopg2",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )


def _register_models() -> None:
    """Import all ORM model modules so relationship string lookups always resolve."""
    from cctv_attendance.modules.attendance import models as _attendance_models  # noqa: F401
    from cctv_attendance.modules.audit import models as _audit_models  # noqa: F401
    from cctv_attendance.modules.employees import models as _employee_models  # noqa: F401
    from cctv_attendance.modules.leaves import models as _leave_models  # noqa: F401
    from cctv_attendance.modules.users import models as _user_models  # noqa: F401


def get_engine() -> Engine:
    global _engine, _session_factory
    if _engine is None:
        with _lock:
            if _engine is None:
                _register_models()
                settings = load_settings()
                url = build_database_url()
                url_str = str(url)
                engine_kwargs: dict = {"pool_pre_ping": True}
                if not url_str.startswith("sqlite"):
                    engine_kwargs.update(
                        pool_size=settings.db_pool_size,
                        max_overflow=settings.db_max_overflow,
                    )
                _engine = create_engine(url, **engine_kwargs)
                _session_factory = sessionmaker(
                    bind=_engine,
                    autoflush=False,
                    expire_on_commit=False,
                )
    return _engine


def dispose_engine() -> None:
    global _engine, _session_factory
    with _lock:
        if _engine is not None:
            _engine.dispose()
        _engine = None
        _session_factory = None


@contextmanager
def session_scope() -> Iterator[Session]:
    get_engine()
    assert _session_factory is not None
    session = _session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a transactional database session."""
    with session_scope() as session:
        yield session


def init_db() -> None:
    """Ensure all ORM models are registered and create missing tables."""
    _register_models()
    Base.metadata.create_all(bind=get_engine())
