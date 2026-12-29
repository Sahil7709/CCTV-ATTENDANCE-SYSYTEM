"""Thread-safe YuNet + SFace wrapper with vectorized cosine matching."""

import threading
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class DetectedFace:
    bbox: tuple[int, int, int, int]
    score: float
    embedding: np.ndarray


class FaceEngine:
    def __init__(
        self,
        detector_model: Path,
        recognizer_model: Path,
        *,
        threshold: float = 0.55,
        max_image_side: int = 1280,
        max_image_pixels: int = 20_000_000,
    ) -> None:
        if not detector_model.exists():
            raise FileNotFoundError(f"Detector model not found: {detector_model}")
        if not recognizer_model.exists():
            raise FileNotFoundError(f"Recognizer model not found: {recognizer_model}")

        self._detector = cv2.FaceDetectorYN.create(
            str(detector_model), "", (320, 320), 0.7, 0.3, 5000
        )
        self._recognizer = cv2.FaceRecognizerSF.create(str(recognizer_model), "")
        self._lock = threading.Lock()
        self.threshold = threshold
        self.max_image_side = max_image_side
        self.max_image_pixels = max_image_pixels

    def decode_image(self, data: bytes) -> np.ndarray | None:
        arr = np.frombuffer(data, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return None
        h, w = img.shape[:2]
        if h * w > self.max_image_pixels:
            raise ValueError("Image resolution exceeds allowed limit.")
        if max(h, w) > self.max_image_side:
            scale = self.max_image_side / max(h, w)
            img = cv2.resize(img, (int(w * scale), int(h * scale)))
        return img

    def detect_and_embed(self, frame: np.ndarray) -> list[DetectedFace]:
        h, w = frame.shape[:2]
        with self._lock:
            self._detector.setInputSize((w, h))
            _, faces = self._detector.detect(frame)
            if faces is None:
                return []
            results: list[DetectedFace] = []
            for f in faces:
                aligned = self._recognizer.alignCrop(frame, f)
                feat = self._recognizer.feature(aligned).astype(np.float32).flatten()
                x, y, bw, bh = f[:4].astype(int)
                results.append(
                    DetectedFace(
                        bbox=(int(x), int(y), int(bw), int(bh)),
                        score=float(f[14]),
                        embedding=feat,
                    )
                )
            return results

    def extract_single_embedding(self, image_bytes: bytes) -> tuple[np.ndarray | None, str]:
        try:
            img = self.decode_image(image_bytes)
        except ValueError:
            return None, "image resolution too large"
        if img is None:
            return None, "not a valid image"

        faces = self.detect_and_embed(img)
        if len(faces) == 0:
            return None, "no face found"
        if len(faces) > 1:
            return None, "more than one face"
        return faces[0].embedding.reshape(1, -1), "ok"

    def match_normalized(
        self,
        embedding: np.ndarray,
        labels: list[str],
        matrix: np.ndarray | None,
    ) -> tuple[str | None, float]:
        if matrix is None or not labels:
            return None, -1.0
        vec = embedding.astype(np.float32).flatten()
        norm = float(np.linalg.norm(vec))
        if norm == 0.0:
            return None, -1.0
        sims = matrix @ (vec / norm)
        best_idx = int(np.argmax(sims))
        best_score = float(sims[best_idx])
        if best_score >= self.threshold:
            return labels[best_idx], best_score
        return None, best_score
