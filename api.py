import datetime as dt
import glob
import os
import re

import cv2
import numpy as np

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

import db

app = FastAPI(title="CCTV Attendance API")

# Face models (same ones used by the attendance script)
detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000
)
recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx", ""
)

# Allows the React app (running on another port) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/attendance/today")
def attendance_today():
    return db.get_attendance(dt.date.today())


@app.get("/attendance")
def attendance_by_date(date: dt.date):
    return db.get_attendance(date)


@app.get("/employees")
def employees():
    return db.get_employees()



@app.get("/enrolled")
def enrolled():
    people = []
    for path in sorted(glob.glob("embeddings/*.npy")):
        people.append(
            {
                "name": os.path.splitext(os.path.basename(path))[0],
                "samples": int(np.load(path).shape[0]),
            }
        )
    return people


@app.post("/enroll")
async def enroll(name: str = Form(...), files: list[UploadFile] = File(...)):
    name = name.strip()
    if not re.fullmatch(r"[A-Za-z0-9 _.-]+", name):
        raise HTTPException(
            status_code=400,
            detail="Name can only contain letters, numbers, spaces, _ . -",
        )

    samples = []
    results = []

    for f in files:
        data = await f.read()
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            results.append({"file": f.filename, "status": "not a valid image"})
            continue

        # shrink very large phone photos so detection stays fast
        h, w = img.shape[:2]
        if max(h, w) > 1280:
            scale = 1280 / max(h, w)
            img = cv2.resize(img, (int(w * scale), int(h * scale)))
            h, w = img.shape[:2]

        detector.setInputSize((w, h))
        _, faces = detector.detect(img)

        if faces is None:
            results.append({"file": f.filename, "status": "no face found"})
        elif len(faces) > 1:
            results.append({"file": f.filename, "status": "more than one face"})
        else:
            aligned = recognizer.alignCrop(img, faces[0])
            samples.append(recognizer.feature(aligned))
            results.append({"file": f.filename, "status": "ok"})

    total = 0
    if samples:
        os.makedirs("embeddings", exist_ok=True)
        path = f"embeddings/{name}.npy"
        new = np.vstack(samples)
        if os.path.exists(path):  # same name again = add more samples
            new = np.vstack([np.load(path), new])
        np.save(path, new)
        total = int(new.shape[0])

    return {"name": name, "saved": len(samples), "total_samples": total, "results": results}