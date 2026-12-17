import datetime as dt
import glob
import os
import time

import cv2
import numpy as np

import db

# ---------------- settings ----------------
# One entry per camera: a video file, 0 for the webcam, or an rtsp:// link
SOURCES = ["test1.mp4"]
CAMERA_NAMES = ["Camera 1"]  # same number of entries as SOURCES
EMB_DIR = "embeddings_test"              # use "embeddings" for real employees
THRESHOLD = 0.55
CONFIRM_HITS = 5   # matches needed before attendance counts
# ------------------------------------------

FONT = cv2.FONT_HERSHEY_SIMPLEX
TILE_W = 640 if len(SOURCES) <= 2 else 480
TILE_H = TILE_W * 3 // 4

detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000
)
recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx", ""
)

people = {}
for path in glob.glob(EMB_DIR + "/*.npy"):
    people[os.path.splitext(os.path.basename(path))[0]] = np.load(path)
print("Loaded:", list(people.keys()))


def identify(feat):
    best_name, best_score = "Unknown", -1.0
    for person, samples in people.items():
        for i in range(len(samples)):
            score = recognizer.match(
                feat, samples[i:i + 1], cv2.FaceRecognizerSF_FR_COSINE
            )
            if score > best_score:
                best_score = score
                best_name = person if score >= THRESHOLD else "Unknown"
    return best_name, best_score


def process_frame(frame):
    """Finds faces, draws boxes on the frame, returns the set of recognized names."""
    names = set()
    h, w = frame.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)
    if faces is not None:
        for f in faces:
            feat = recognizer.feature(recognizer.alignCrop(frame, f))
            name, score = identify(feat)
            if name != "Unknown":
                names.add(name)
            x, y, bw, bh = f[:4].astype(int)
            color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 2)
            cv2.putText(frame, f"{name} {score:.2f}", (x, max(y - 8, 15)),
                        FONT, 0.6, color, 2)
    return names


caps = [cv2.VideoCapture(s) for s in SOURCES]
ended = [False] * len(caps)
attendance = {}  # (name, date) -> {"in": datetime, "last": datetime}
hits = {}
last_db = {}

while True:
    tiles = []
    matched = set()

    for i, cap in enumerate(caps):
        tile = None
        if not ended[i]:
            ok, frame = cap.read()
            if ok:
                matched |= process_frame(frame)
                tile = cv2.resize(frame, (TILE_W, TILE_H))
            else:
                ended[i] = True
        if tile is None:
            tile = np.zeros((TILE_H, TILE_W, 3), np.uint8)
            cv2.putText(tile, "No signal", (20, TILE_H // 2), FONT, 1,
                        (150, 150, 150), 2)
        cv2.putText(tile, CAMERA_NAMES[i], (10, 28), FONT, 0.8, (0, 255, 255), 2)
        tiles.append(tile)

    if all(ended):
        break

    now = dt.datetime.now()
    today = now.date().isoformat()

    for name in matched:
        hits[name] = hits.get(name, 0) + 1
        if hits[name] >= CONFIRM_HITS:
            key = (name, today)
            if key not in attendance:
                attendance[key] = {"in": now, "last": now}
                print(f"IN: {name} at {now.strftime('%H:%M:%S')}")
                db.mark_seen(name, now)
                last_db[name] = time.time()
            else:
                attendance[key]["last"] = now
                if time.time() - last_db.get(name, 0) > 5:
                    db.mark_seen(name, now)
                    last_db[name] = time.time()

    for name in list(hits):
        if name not in matched:
            hits[name] = max(0, hits[name] - 1)

    combined = np.hstack(tiles)
    present = sorted(n for (n, d) in attendance if d == today)
    bar = np.zeros((40, combined.shape[1], 3), np.uint8)
    text = f"Present today ({len(present)}): " + ", ".join(present)
    cv2.putText(bar, text[:160], (10, 27), FONT, 0.6, (255, 255, 255), 1)
    combined = np.vstack([combined, bar])

    cv2.imshow("CCTV Attendance - Live", combined)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

for cap in caps:
    cap.release()
cv2.destroyAllWindows()