import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parents[3]


def _resolve_path(raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else (BACKEND_ROOT / path).resolve()


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url_override: str | None
    db_name: str
    db_user: str
    db_password: str | None
    db_host: str
    db_port: int
    db_pool_size: int
    db_max_overflow: int
    jwt_secret_key: str
    jwt_expire_minutes: int
    login_rate_limit_per_min: int
    cors_origins: tuple[str, ...]
    models_dir: Path
    embeddings_dir: Path
    detector_model: Path
    recognizer_model: Path
    face_threshold: float
    confirm_hits: int
    max_upload_files: int
    max_file_bytes: int
    max_image_side: int
    max_image_pixels: int
    camera_sources: tuple[str, ...]
    camera_names: tuple[str, ...]
    headless: bool
    reconnect_delay_sec: float
    report_interval_sec: float
    rtsp_url: str | None
    auto_seed_admin: bool
    seed_admin_email: str | None
    seed_admin_password: str | None
    seed_admin_name: str
    office_start_time: str
    late_grace_minutes: int
    lunch_start_time: str
    lunch_end_time: str
    lunch_grace_minutes: int
    tea_start_time: str
    tea_end_time: str
    office_end_time: str
    event_gap_minutes: int
    log_level: str


def load_settings() -> Settings:
    load_dotenv(BACKEND_ROOT / ".env")

    models_dir = _resolve_path(os.getenv("MODELS_DIR", "models"))
    embeddings_dir = _resolve_path(os.getenv("EMBEDDINGS_DIR", "embeddings"))

    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    cors_origins = tuple(o.strip().rstrip("/") for o in raw_origins.split(",") if o.strip())

    raw_sources = os.getenv("CAMERA_SOURCES", "0")
    sources = tuple(s.strip() for s in raw_sources.split(",") if s.strip())
    raw_names = os.getenv("CAMERA_NAMES", "")
    names_in = tuple(n.strip() for n in raw_names.split(",") if n.strip())
    camera_names = tuple(
        names_in[i] if i < len(names_in) else f"Camera {i + 1}" for i in range(len(sources))
    )

    return Settings(
        database_url_override=os.getenv("DATABASE_URL") or None,
        db_name=os.getenv("DB_NAME", "Cctv-attendance"),
        db_user=os.getenv("DB_USER", "postgres"),
        db_password=os.getenv("DB_PASSWORD") or None,
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=int(os.getenv("DB_PORT", "5432")),
        db_pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
        db_max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", "").strip(),
        jwt_expire_minutes=int(os.getenv("JWT_EXPIRE_MINUTES", "60")),
        login_rate_limit_per_min=int(os.getenv("LOGIN_RATE_LIMIT_PER_MIN", "10")),
        cors_origins=cors_origins,
        models_dir=models_dir,
        embeddings_dir=embeddings_dir,
        detector_model=models_dir / "face_detection_yunet_2023mar.onnx",
        recognizer_model=models_dir / "face_recognition_sface_2021dec.onnx",
        face_threshold=float(os.getenv("FACE_THRESHOLD", "0.55")),
        confirm_hits=int(os.getenv("CONFIRM_HITS", "5")),
        max_upload_files=int(os.getenv("MAX_UPLOAD_FILES", "10")),
        max_file_bytes=int(os.getenv("MAX_FILE_BYTES", str(5 * 1024 * 1024))),
        max_image_side=int(os.getenv("MAX_IMAGE_SIDE", "1280")),
        max_image_pixels=int(os.getenv("MAX_IMAGE_PIXELS", "20000000")),
        camera_sources=sources,
        camera_names=camera_names,
        headless=_parse_bool(os.getenv("HEADLESS"), default=False),
        reconnect_delay_sec=float(os.getenv("RECONNECT_DELAY_SEC", "5")),
        report_interval_sec=float(os.getenv("REPORT_INTERVAL_SEC", "5")),
        rtsp_url=os.getenv("RTSP_URL") or None,
        auto_seed_admin=_parse_bool(os.getenv("AUTO_SEED_ADMIN"), default=False),
        seed_admin_email=os.getenv("SEED_ADMIN_EMAIL") or None,
        seed_admin_password=os.getenv("SEED_ADMIN_PASSWORD") or None,
        seed_admin_name=os.getenv("SEED_ADMIN_NAME", "System Administrator").strip(),
        office_start_time=os.getenv("OFFICE_START_TIME", "10:00").strip(),
        late_grace_minutes=int(os.getenv("LATE_GRACE_MINUTES", "15")),
        lunch_start_time=os.getenv("LUNCH_START_TIME", "13:00").strip(),
        lunch_end_time=os.getenv("LUNCH_END_TIME", "13:45").strip(),
        lunch_grace_minutes=int(os.getenv("LUNCH_GRACE_MINUTES", "15")),
        tea_start_time=os.getenv("TEA_START_TIME", "16:00").strip(),
        tea_end_time=os.getenv("TEA_END_TIME", "16:15").strip(),
        office_end_time=os.getenv("OFFICE_END_TIME", "19:00").strip(),
        event_gap_minutes=int(os.getenv("EVENT_GAP_MINUTES", "5")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


def validate_jwt_secret(secret: str) -> str:
    if len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must be set and at least 32 characters long. "
            "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
        )
    return secret
