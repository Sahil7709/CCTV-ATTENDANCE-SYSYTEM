

import os
import cv2
from dotenv import load_dotenv

load_dotenv()

# Read the RTSP URL securely from .env
URL = os.getenv("RTSP_URL")

if not URL:
    print("RTSP_URL is not configured.")
    raise SystemExit

# Use TCP for a stable CCTV connection
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"

cap = cv2.VideoCapture(URL, cv2.CAP_FFMPEG)
cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)
cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000)

if not cap.isOpened():
    print("Cannot open CCTV stream. Check URL and credentials.")
    raise SystemExit

print("CCTV connected successfully!")
print("Waiting for live frames...")

while True:
    ok, frame = cap.read()

    if not ok:
        print("Lost the stream.")
        break

    cv2.imshow("Live CCTV Stream", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
