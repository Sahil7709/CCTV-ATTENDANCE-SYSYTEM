"""Lazy background camera capture & JPEG snapshot manager (credentials never exposed)."""

from dataclasses import dataclass
import logging
import os
import threading
import time

import cv2
import numpy as np
from sqlalchemy import select

from cctv_attendance.core.config import load_settings
from cctv_attendance.core.database import session_scope
from cctv_attendance.modules.employees.models import Employee
from cctv_attendance.modules.face_engine.service import get_embedding_store, get_face_engine

logger = logging.getLogger(__name__)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def _source_type(raw: str) -> str:
    if raw.isdigit():
        return "webcam"
    if raw.lower().startswith("rtsp://"):
        return "rtsp"
    return "video"


def _open_capture(raw: str) -> cv2.VideoCapture:
    source: int | str = int(raw) if raw.isdigit() else raw
    if isinstance(source, str) and source.lower().startswith("rtsp://"):
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 8000)
        cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 8000)
        return cap
    return cv2.VideoCapture(source)


@dataclass
class _WorkerState:
    camera_id: int
    name: str
    raw_source: str
    thread: threading.Thread | None = None
    stop_event: threading.Event | None = None
    connected: bool = False
    latest_frame: np.ndarray | None = None
    last_access: float = 0.0
    lock: threading.Lock = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.lock = threading.Lock()


class CameraStreamManager:
    def __init__(self, idle_timeout_sec: float = 60.0) -> None:
        self._idle_timeout_sec = idle_timeout_sec
        self._guard = threading.Lock()
        self._workers: dict[int, _WorkerState] = {}
        self._config_key: tuple[tuple[str, ...], tuple[str, ...]] | None = None
        self._labels: list[str] = []
        self._matrix: np.ndarray | None = None
        self._id_to_name: dict[str, str] = {}
        self._last_emb_reload = 0.0

    def _sync_config(self) -> None:
        settings = load_settings()
        key = (settings.camera_sources, settings.camera_names)
        if key == self._config_key:
            return
        self._stop_all_locked()
        self._workers = {
            idx: _WorkerState(camera_id=idx, name=name, raw_source=src)
            for idx, (src, name) in enumerate(
                zip(settings.camera_sources, settings.camera_names, strict=False)
            )
        }
        self._config_key = key

    def _stop_all_locked(self) -> None:
        for state in self._workers.values():
            if state.stop_event is not None:
                state.stop_event.set()
        self._workers = {}

    def stop_all(self) -> None:
        with self._guard:
            self._stop_all_locked()
            self._config_key = None

    def list_cameras(self) -> list[dict]:
        with self._guard:
            self._sync_config()
            result: list[dict] = []
            for cam_id in sorted(self._workers):
                state = self._workers[cam_id]
                active = state.thread is not None and state.thread.is_alive()
                result.append(
                    {
                        "id": cam_id,
                        "name": state.name,
                        "source_type": _source_type(state.raw_source),
                        "active": active,
                        "connected": active and state.connected,
                    }
                )
            return result

    def _ensure_started(self, camera_id: int) -> _WorkerState | None:
        with self._guard:
            self._sync_config()
            state = self._workers.get(camera_id)
            if state is None:
                return None
            state.last_access = time.monotonic()
            if state.thread is None or not state.thread.is_alive():
                stop_event = threading.Event()
                state.stop_event = stop_event
                thread = threading.Thread(
                    target=self._run_worker,
                    args=(state, stop_event),
                    daemon=True,
                    name=f"live-cam-{camera_id}",
                )
                state.thread = thread
                thread.start()
            return state

    def _run_worker(self, state: _WorkerState, stop_event: threading.Event) -> None:
        settings = load_settings()
        is_file = _source_type(state.raw_source) == "video"
        while not stop_event.is_set():
            if time.monotonic() - state.last_access > self._idle_timeout_sec:
                logger.info("Stopping idle live-view stream: %s", state.name)
                break

            cap = _open_capture(state.raw_source)
            if not cap.isOpened():
                with state.lock:
                    state.connected = False
                cap.release()
                if is_file:
                    break
                stop_event.wait(settings.reconnect_delay_sec)
                continue

            logger.info("Live-view connected: %s", state.name)
            with state.lock:
                state.connected = True
            try:
                while not stop_event.is_set():
                    if time.monotonic() - state.last_access > self._idle_timeout_sec:
                        logger.info("Stopping idle live-view stream: %s", state.name)
                        return
                    ok, frame = cap.read()
                    if not ok:
                        with state.lock:
                            state.connected = False
                        if is_file:
                            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            continue
                        break
                    with state.lock:
                        state.latest_frame = frame
                        state.connected = True
            finally:
                cap.release()
                with state.lock:
                    state.connected = False

            if is_file:
                break
            stop_event.wait(settings.reconnect_delay_sec)

    def _refresh_embeddings_if_needed(self) -> None:
        now = time.monotonic()
        if now - self._last_emb_reload < 30.0:
            return
        labels, matrix = get_embedding_store().load_all_normalized()
        with session_scope() as session:
            rows = session.execute(
                select(Employee.id, Employee.name).where(Employee.is_active.is_(True))
            ).all()
            id_to_name = {emp_id: name for emp_id, name in rows}
        self._labels = labels
        self._matrix = matrix
        self._id_to_name = id_to_name
        self._last_emb_reload = now

    def get_snapshot_jpeg(
        self,
        camera_id: int,
        *,
        overlay: bool = True,
        wait_timeout_sec: float = 4.0,
    ) -> tuple[bytes | None, bool]:
        """Return (jpeg_bytes, camera_exists)."""
        state = self._ensure_started(camera_id)
        if state is None:
            return None, False

        deadline = time.monotonic() + wait_timeout_sec
        frame: np.ndarray | None = None
        while time.monotonic() < deadline:
            with state.lock:
                if state.latest_frame is not None:
                    frame = state.latest_frame.copy()
                    break
            time.sleep(0.1)

        if frame is None:
            return None, True

        if overlay:
            try:
                self._refresh_embeddings_if_needed()
                engine = get_face_engine()
                for face in engine.detect_and_embed(frame):
                    emp_id, score = engine.match_normalized(
                        face.embedding, self._labels, self._matrix
                    )
                    if emp_id and emp_id in self._id_to_name:
                        label = f"{self._id_to_name[emp_id]} {score:.2f}"
                        color = (0, 220, 0)
                    else:
                        label = f"Unknown {score:.2f}" if score >= 0 else "Unknown"
                        color = (0, 0, 235)
                    x, y, bw, bh = face.bbox
                    cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 2)
                    cv2.putText(frame, label, (x, max(y - 8, 16)), FONT, 0.55, color, 2)
            except Exception as exc:
                logger.warning("Face overlay skipped for %s: %s", state.name, exc)

        ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        if not ok:
            return None, True
        return encoded.tobytes(), True


camera_manager = CameraStreamManager()
