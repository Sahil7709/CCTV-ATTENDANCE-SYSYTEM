import csv
import datetime as dt
import glob
import os
import time
import cv2
import numpy as np
import db

THRESHOLD = 0.55
CONFIRM_HITS = 5  # frames a person must be matched before attendance counts

detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000
)
recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx", ""
)

people = {}
EMB_DIR = "embeddings_test"  # use "embeddings" for real employees
for path in glob.glob(EMB_DIR + "/*.npy"):
    person = os.path.splitext(os.path.basename(path))[0]
    people[person] = np.load(path)
print("Loaded:", list(people.keys()))

attendance = {}  # (name, date) -> {"in": datetime, "last": datetime}
hits = {}
last_db = {}  # when we last wrote each person to the database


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


def save_csv():
    with open("attendance.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "date", "in_time", "last_seen"])
        for (name, date), rec in attendance.items():
            w.writerow([name, date, rec["in"].strftime("%H:%M:%S"),
                        rec["last"].strftime("%H:%M:%S")])


# 0 = laptop webcam
# "test1.mp4" = a recorded video file (must be in the project folder)
# "rtsp://user:password@camera-ip:554/stream" = live CCTV stream
SOURCE = "test2.mp4"
cap = cv2.VideoCapture(SOURCE)
last_save = 0

while True:
    ok, frame = cap.read()
    if not ok:
        break

    h, w = frame.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)

    matched = set()
    if faces is not None:
        for f in faces:
            feat = recognizer.feature(recognizer.alignCrop(frame, f))
            name, score = identify(feat)
            if name != "Unknown":
                matched.add(name)

            x, y, bw, bh = f[:4].astype(int)
            color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 2)
            cv2.putText(frame, f"{name} {score:.2f}", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    now = dt.datetime.now()
    today = now.date().isoformat()

    for name in matched:
        hits[name] = hits.get(name, 0) + 1
        if hits[name] >= CONFIRM_HITS:
            key = (name, today)
            if key not in attendance:
                attendance[key] = {"in": now, "last": now}
                print(f"IN: {name} at {now.strftime('%H:%M:%S')}")
                save_csv()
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

    if time.time() - last_save > 10:
        save_csv()
        last_save = time.time()

    cv2.imshow("attendance", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

save_csv()
cap.release()
cv2.destroyAllWindows()