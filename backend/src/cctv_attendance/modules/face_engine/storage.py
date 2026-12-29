"""Safe UUID-based storage for face embedding matrices (.npy)."""

import threading
from pathlib import Path

import numpy as np

from cctv_attendance.core.security import validate_safe_id


class EmbeddingStore:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self._lock = threading.Lock()

    def _path_for(self, employee_id: str) -> Path:
        safe_id = validate_safe_id(employee_id)
        target = (self.base_dir / f"{safe_id}.npy").resolve()
        if not target.is_relative_to(self.base_dir):
            raise ValueError("Resolved embedding path escapes embeddings directory.")
        return target

    def sample_counts(self) -> dict[str, int]:
        if not self.base_dir.exists():
            return {}
        counts: dict[str, int] = {}
        for path in sorted(self.base_dir.glob("*.npy")):
            if path.name.endswith(".tmp.npy"):
                continue
            arr = np.load(path, allow_pickle=False)
            if arr.ndim == 2:
                counts[path.stem] = int(arr.shape[0])
        return counts

    def append(self, employee_id: str, new_samples: np.ndarray) -> int:
        if new_samples.ndim != 2 or new_samples.shape[0] == 0:
            raise ValueError("new_samples must be a non-empty 2D array.")

        with self._lock:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            path = self._path_for(employee_id)
            if path.exists():
                existing = np.load(path, allow_pickle=False)
                combined = np.vstack([existing, new_samples]).astype(np.float32)
            else:
                combined = new_samples.astype(np.float32)

            tmp_path = path.with_suffix(".tmp.npy")
            np.save(tmp_path, combined, allow_pickle=False)
            tmp_path.replace(path)
            return int(combined.shape[0])

    def delete(self, employee_id: str) -> bool:
        with self._lock:
            path = self._path_for(employee_id)
            if not path.exists():
                return False
            path.unlink()
            return True

    def load_all_normalized(self) -> tuple[list[str], np.ndarray | None]:
        if not self.base_dir.exists():
            return [], None

        labels: list[str] = []
        chunks: list[np.ndarray] = []
        for path in sorted(self.base_dir.glob("*.npy")):
            if path.name.endswith(".tmp.npy"):
                continue
            arr = np.load(path, allow_pickle=False).astype(np.float32)
            if arr.ndim != 2 or arr.shape[0] == 0:
                continue
            norms = np.linalg.norm(arr, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            chunks.append(arr / norms)
            labels.extend([path.stem] * arr.shape[0])

        if not chunks:
            return [], None
        return labels, np.vstack(chunks)
