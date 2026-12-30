"""Multi-camera CCTV/webcam attendance tracker using SQLAlchemy ORM + FaceEngine."""

import datetime as dt
import logging
import os
import threading
import time

import cv2
import numpy as np
from sqlalchemy import select

from cctv_attendance.core.config import Settings, load_settings
from cctv_attendance.core.database import init_db, session_scope
from cctv_attendance.core.logging_config import configure_logging
from cctv_attendance.modules.attendance.service import mark_seen_by_employee_id
from cctv_attendance.modules.employees.models import Employee
from cctv_attendance.modules.face_engine.engine import FaceEngine
from cctv_attendance.modules.face_engine.storage import EmbeddingStore

logger = logging.getLogger(__name__)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def _parse_source(raw: str) -> int | str:
    return int(raw) if raw.isdigit() else raw


def _open_capture(source: int | str) -> cv2.VideoCapture:
    if isinstance(source, str) and source.lower().startswith("rtsp://"):
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
        cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)
        cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000)
        return cap
    return cv2.VideoCapture(source)


def _load_employee_names() -> dict[str, str]:
    with session_scope() as session:
        stmt = select(Employee.id, Employee.name).where(Employee.is_active.is_(True))
        rows = session.execute(stmt).all()
        return {emp_id: name for emp_id, name in rows}


def _grid_layout(tiles: list[np.ndarray]) -> np.ndarray:
    count = len(tiles)
    if count == 1:
        return tiles[0]
    cols = 2 if count <= 4 else 3
    tile_h, tile_w = tiles[0].shape[:2]
    rows_imgs = []
    for i in range(0, count, cols):
        chunk = tiles[i : i + cols]
        while len(chunk) < cols:
            chunk.append(np.zeros((tile_h, tile_w, 3), np.uint8))
        rows_imgs.append(np.hstack(chunk))
    return np.vstack(rows_imgs)


class CameraWorker(threading.Thread):
    def __init__(self, source: str, name: str, reconnect_delay: float) -> None:
        super().__init__(daemon=True, name=f"cam-{name}")
        self.source = _parse_source(source)
        self.camera_name = name
        self.reconnect_delay = reconnect_delay
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._latest_frame: np.ndarray | None = None

    def stop(self) -> None:
        self._stop_event.set()

    def latest(self) -> np.ndarray | None:
        with self._lock:
            return None if self._latest_frame is None else self._latest_frame.copy()

    def run(self) -> None:
        is_file = isinstance(self.source, str) and not self.source.lower().startswith("rtsp://")
        while not self._stop_event.is_set():
            cap = _open_capture(self.source)
            if not cap.isOpened():
                logger.warning(
                    "Cannot open %s; retrying in %.1fs",
                    self.camera_name,
                    self.reconnect_delay,
                )
                cap.release()
                if is_file:
                    return
                self._stop_event.wait(self.reconnect_delay)
                continue

            logger.info("Connected to %s", self.camera_name)
            try:
                while not self._stop_event.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        if is_file:
                            logger.info("Reached end of video for %s", self.camera_name)
                            return
                        logger.warning(
                            "Lost %s; reconnecting in %.1fs",
                            self.camera_name,
                            self.reconnect_delay,
                        )
                        break
                    with self._lock:
                        self._latest_frame = frame
            finally:
                cap.release()

            if is_file:
                return
            self._stop_event.wait(self.reconnect_delay)


def run_tracker(settings: Settings | None = None) -> None:
    cfg = settings or load_settings()
    configure_logging(cfg.log_level)
    init_db()

    engine = FaceEngine(
        cfg.detector_model,
        cfg.recognizer_model,
        threshold=cfg.face_threshold,
        max_image_side=cfg.max_image_side,
        max_image_pixels=cfg.max_image_pixels,
    )
    store = EmbeddingStore(cfg.embeddings_dir)

    labels, matrix = store.load_all_normalized()
    id_to_name = _load_employee_names()
    last_reload = time.monotonic()
    logger.info("Loaded embeddings for %d unique employee(s)", len(set(labels)))

    workers = [
        CameraWorker(src, name, cfg.reconnect_delay_sec)
        for src, name in zip(cfg.camera_sources, cfg.camera_names, strict=False)
    ]
    for w in workers:
        w.start()

    hits: dict[str, int] = {}
    last_db_write: dict[str, float] = {}
    present_today: set[str] = set()
    active_day = dt.date.today()

    try:
        while True:
            now_mono = time.monotonic()
            if now_mono - last_reload > 30:
                labels, matrix = store.load_all_normalized()
                id_to_name = _load_employee_names()
                last_reload = now_mono

            today = dt.date.today()
            if today != active_day:
                active_day = today
                present_today.clear()
                hits.clear()

            matched_cameras: dict[str, str] = {}
            tiles: list[np.ndarray] = []

            for worker in workers:
                frame = worker.latest()
                if frame is None:
                    tile = np.zeros((480, 640, 3), np.uint8)
                    cv2.putText(tile, "No signal", (20, 240), FONT, 1, (150, 150, 150), 2)
                else:
                    for face in engine.detect_and_embed(frame):
                        emp_id, score = engine.match_normalized(face.embedding, labels, matrix)
                        if emp_id and emp_id in id_to_name:
                            matched_cameras.setdefault(emp_id, worker.camera_name)
                            display = id_to_name[emp_id]
                            color = (0, 255, 0)
                        else:
                            display = "Unknown"
                            color = (0, 0, 255)
                        if not cfg.headless:
                            x, y, bw, bh = face.bbox
                            cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 2)
                            cv2.putText(
                                frame,
                                f"{display} {score:.2f}",
                                (x, max(y - 8, 15)),
                                FONT,
                                0.6,
                                color,
                                2,
                            )
                    tile = cv2.resize(frame, (640, 480)) if not cfg.headless else frame
                if not cfg.headless:
                    cv2.putText(tile, worker.camera_name, (10, 28), FONT, 0.8, (0, 255, 255), 2)
                    tiles.append(tile)

            now = dt.datetime.now()
            matched_ids = set(matched_cameras.keys())
            for emp_id, cam_name in matched_cameras.items():
                hits[emp_id] = hits.get(emp_id, 0) + 1
                if hits[emp_id] >= cfg.confirm_hits:
                    if now_mono - last_db_write.get(emp_id, 0.0) >= cfg.report_interval_sec:
                        with session_scope() as session:
                            mark_seen_by_employee_id(session, emp_id, now, camera_name=cam_name)
                        last_db_write[emp_id] = now_mono
                        if emp_id not in present_today:
                            present_today.add(emp_id)
                            logger.info(
                                "IN: %s at %s",
                                id_to_name.get(emp_id, emp_id),
                                now.strftime("%H:%M:%S"),
                            )

            for emp_id in list(hits):
                if emp_id not in matched_ids:
                    hits[emp_id] = max(0, hits[emp_id] - 1)

            if cfg.headless:
                if not any(w.is_alive() for w in workers):
                    break
                time.sleep(0.05)
            else:
                combined = _grid_layout(tiles)
                bar = np.zeros((40, combined.shape[1], 3), np.uint8)
                names = sorted(id_to_name.get(i, i) for i in present_today)
                cv2.putText(
                    bar,
                    f"Present today ({len(names)}): " + ", ".join(names)[:160],
                    (10, 27),
                    FONT,
                    0.6,
                    (255, 255, 255),
                    1,
                )
                cv2.imshow("CCTV Attendance - Live", np.vstack([combined, bar]))
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    except KeyboardInterrupt:
        logger.info("Tracker interrupted by user")
    finally:
        for w in workers:
            w.stop()
        if not cfg.headless:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    run_tracker()
