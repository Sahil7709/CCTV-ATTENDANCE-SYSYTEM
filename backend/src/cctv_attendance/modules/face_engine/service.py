"""Lazy singleton access to FaceEngine and EmbeddingStore for API requests."""

import threading

from cctv_attendance.core.config import load_settings
from cctv_attendance.modules.face_engine.engine import FaceEngine
from cctv_attendance.modules.face_engine.storage import EmbeddingStore

_lock = threading.Lock()
_engine: FaceEngine | None = None
_store: EmbeddingStore | None = None


def get_embedding_store() -> EmbeddingStore:
    global _store
    if _store is None:
        with _lock:
            if _store is None:
                settings = load_settings()
                _store = EmbeddingStore(settings.embeddings_dir)
    return _store


def get_face_engine() -> FaceEngine:
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                settings = load_settings()
                _engine = FaceEngine(
                    settings.detector_model,
                    settings.recognizer_model,
                    threshold=settings.face_threshold,
                    max_image_side=settings.max_image_side,
                    max_image_pixels=settings.max_image_pixels,
                )
    return _engine


def reset_face_engine() -> None:
    global _engine, _store
    with _lock:
        _engine = None
        _store = None
