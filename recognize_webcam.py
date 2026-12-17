import glob
import os
import cv2
import numpy as np

THRESHOLD = 0.55  # cosine similarity; higher score = more similar

detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000
)
recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx", ""
)

# Load all saved people
people = {}
for path in glob.glob("embeddings/*.npy"):
    person = os.path.splitext(os.path.basename(path))[0]
    people[person] = np.load(path)
print("Loaded:", list(people.keys()))

cap = cv2.VideoCapture(0)

while True:
    ok, frame = cap.read()
    if not ok:
        break

    h, w = frame.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)

    if faces is not None:
        for f in faces:
            aligned = recognizer.alignCrop(frame, f)
            feat = recognizer.feature(aligned)

            best_name, best_score = "Unknown", -1.0
            for person, samples in people.items():
                for i in range(len(samples)):
                    score = recognizer.match(
                        feat, samples[i:i + 1], cv2.FaceRecognizerSF_FR_COSINE
                    )
                    if score > best_score:
                        best_score = score
                        if score >= THRESHOLD:
                            best_name = person
                        else:
                            best_name = "Unknown"

            x, y, bw, bh = f[:4].astype(int)
            color = (0, 255, 0) if best_name != "Unknown" else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 2)
            cv2.putText(frame, f"{best_name} {best_score:.2f}", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    cv2.imshow("recognize", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()