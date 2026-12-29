"""Quick diagnostic to verify RTSP_URL from backend/.env."""

import os
import sys
from urllib.parse import urlsplit

import cv2

from cctv_attendance.core.config import load_settings


def _mask_rtsp_url(url: str) -> str:
    parts = urlsplit(url)
    host = parts.hostname or ""
    port = f":{parts.port}" if parts.port else ""
    user = f"{parts.username}:***@" if parts.username else ""
    return f"{parts.scheme}://{user}{host}{port}{parts.path}"


def main() -> int:
    settings = load_settings()
    if not settings.rtsp_url:
        print("RTSP_URL is not configured in backend/.env.")
        return 1

    print(f"Testing stream: {_mask_rtsp_url(settings.rtsp_url)}")
    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
    cap = cv2.VideoCapture(settings.rtsp_url, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)
    cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000)

    if not cap.isOpened():
        print("Cannot open CCTV stream. Check URL and credentials.")
        return 1

    print("CCTV connected. Press Q to quit.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("Lost the stream.")
                break
            cv2.imshow("Live CCTV Stream", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    sys.exit(main())
