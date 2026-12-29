import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { CameraInfo } from "../types";

interface CameraFeedCardProps {
  camera: CameraInfo;
  overlay: boolean;
  paused: boolean;
  intervalMs: number;
}

export function CameraFeedCard({
  camera,
  overlay,
  paused,
  intervalMs,
}: CameraFeedCardProps) {
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [statusText, setStatusText] = useState("Connecting...");
  const [online, setOnline] = useState(false);

  useEffect(() => {
    if (paused) return;

    let active = true;
    let currentObjectUrl: string | null = null;
    let timerId: number | null = null;
    let controller = new AbortController();

    const scheduleNext = (delayMs: number) => {
      if (!active) return;
      timerId = window.setTimeout(poll, delayMs);
    };

    const poll = () => {
      if (!active) return;
      controller = new AbortController();
      api
        .getCameraSnapshot(camera.id, overlay, controller.signal)
        .then((blob) => {
          if (!active) return;
          const nextUrl = URL.createObjectURL(blob);
          if (currentObjectUrl) {
            URL.revokeObjectURL(currentObjectUrl);
          }
          currentObjectUrl = nextUrl;
          setImageUrl(nextUrl);
          setOnline(true);
          setStatusText("Live");
          scheduleNext(intervalMs);
        })
        .catch((err: unknown) => {
          if (!active) return;
          if (err instanceof DOMException && err.name === "AbortError") return;
          setOnline(false);
          setStatusText(err instanceof Error ? err.message : "Stream unavailable");
          scheduleNext(Math.max(intervalMs, 2000));
        });
    };

    poll();

    return () => {
      active = false;
      controller.abort();
      if (timerId !== null) window.clearTimeout(timerId);
      if (currentObjectUrl) URL.revokeObjectURL(currentObjectUrl);
    };
  }, [camera.id, overlay, paused, intervalMs]);

  return (
    <article className="camera-card">
      <header className="camera-card-header">
        <div>
          <strong>{camera.name}</strong>
          <span className="camera-type">{camera.source_type.toUpperCase()}</span>
        </div>
        <span className={`camera-status ${paused ? "paused" : online ? "online" : "offline"}`}>
          {paused ? "Paused" : statusText}
        </span>
      </header>
      <div className="camera-frame">
        {imageUrl ? (
          <img src={imageUrl} alt={`${camera.name} live view`} />
        ) : (
          <div className="camera-placeholder">{paused ? "Paused" : statusText}</div>
        )}
      </div>
    </article>
  );
}
