import glob
import os
import sys

import cv2
import numpy as np

video = sys.argv[1]
out_dir = sys.argv[2] if len(sys.argv) > 2 else "embeddings_test"

GAP_FRAMES = 30        # this many frames with no face = the person has left
MIN_SCORE = 0.9        # detector confidence needed to use a frame
MIN_FACE_W = 30        # smallest face width (pixels) to use
SAMPLES_PER_PERSON = 8
MIN_PASS_FRAMES = 15   # ignore very short detections (probably false)

detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000
)
recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx", ""
)

os.makedirs(out_dir, exist_ok=True)
for old in glob.glob(os.path.join(out_dir, "CP_Person_*.npy")):
    os.remove(old)

CLUSTER_SIM = 0.45      # similarity needed to count as the same person
MIN_GROUP_FRAMES = 15   # ignore groups smaller than this (likely false detections)


def unit(v):
    v = v.flatten()
    return v / np.linalg.norm(v)


cap = cv2.VideoCapture(video)
groups = []  # each group = one person

while True:
    ok, frame = cap.read()
    if not ok:
        break

    h, w = frame.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)
    if faces is None or len(faces) != 1:
        continue

    f = faces[0]
    if f[14] < MIN_SCORE or f[2] < MIN_FACE_W:
        continue

    feat = recognizer.feature(recognizer.alignCrop(frame, f))
    u = unit(feat)

    best, best_sim = None, -1.0
    for g in groups:
        sim = float(np.dot(u, g["centroid"]))
        if sim > best_sim:
            best, best_sim = g, sim

    if best is not None and best_sim >= CLUSTER_SIM:
        best["feats"].append(feat)
        best["sum"] += u
        best["centroid"] = best["sum"] / np.linalg.norm(best["sum"])
    else:
        groups.append({"feats": [feat], "sum": u.copy(), "centroid": u})

cap.release()

count = 0
for g in groups:
    if len(g["feats"]) < MIN_GROUP_FRAMES:
        continue
    count += 1
    feats = g["feats"]
    idx = np.linspace(0, len(feats) - 1, SAMPLES_PER_PERSON).astype(int)
    samples = np.vstack([feats[i] for i in idx])
    np.save(os.path.join(out_dir, f"CP_Person_{count:02d}.npy"), samples)
    print(f"CP_Person_{count:02d}: {len(feats)} good frames")

print(f"Done. Enrolled {count} people into {out_dir}/")