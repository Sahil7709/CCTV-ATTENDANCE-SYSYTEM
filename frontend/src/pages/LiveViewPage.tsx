import { useEffect, useState } from "react";
import { CameraFeedCard } from "../components/CameraFeedCard";
import { ErrorBanner } from "../components/ErrorBanner";
import { api } from "../services/api";
import type { CameraInfo } from "../types";

export function LiveViewPage() {
  const [cameras, setCameras] = useState<CameraInfo[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [overlay, setOverlay] = useState(true);
  const [paused, setPaused] = useState(false);
  const [intervalMs, setIntervalMs] = useState(500);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    api
      .getCameras(controller.signal)
      .then((data) => {
        if (!active) return;
        if (!Array.isArray(data)) throw new Error("Unexpected response from API.");
        setCameras(data);
        setError("");
        setLoaded(true);
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load cameras.");
        setLoaded(true);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, []);

  return (
    <section>
      <div className="page-header">
        <h1>Live View</h1>
        <div className="controls-bar">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={overlay}
              onChange={(e) => setOverlay(e.target.checked)}
            />
            Face overlay
          </label>
          <select
            aria-label="Refresh interval"
            value={intervalMs}
            onChange={(e) => setIntervalMs(Number(e.target.value))}
          >
            <option value={250}>Fast (~4 fps)</option>
            <option value={500}>Balanced (~2 fps)</option>
            <option value={1000}>Low CPU (~1 fps)</option>
          </select>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => setPaused((p) => !p)}
          >
            {paused ? "Resume" : "Pause"}
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />

      {!loaded ? (
        <p className="muted">Loading cameras...</p>
      ) : cameras.length === 0 ? (
        <div className="card">
          <p className="empty">No cameras configured in CAMERA_SOURCES.</p>
        </div>
      ) : (
        <div className="camera-grid">
          {cameras.map((cam) => (
            <CameraFeedCard
              key={cam.id}
              camera={cam}
              overlay={overlay}
              paused={paused}
              intervalMs={intervalMs}
            />
          ))}
        </div>
      )}
    </section>
  );
}
