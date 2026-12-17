import os
import cv2
import numpy as np

name = input("Enter person's name: ").strip()

detector = cv2.FaceDetectorYN.create(
    "models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000
)
recognizer = cv2.FaceRecognizerSF.create(
    "models/face_recognition_sface_2021dec.onnx", ""
)

os.makedirs("embeddings", exist_ok=True)
saved = []

cap = cv2.VideoCapture(0)
print("Press S to save a sample (only when ONE face is visible). Press Q to finish.")

while True:
    ok, frame = cap.read()
    if not ok:
        break

    h, w = frame.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(frame)

    face_count = 0 if faces is None else len(faces)
    if faces is not None:
        for f in faces:
            x, y, bw, bh = f[:4].astype(int)
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 255, 0), 2)

    cv2.putText(frame, f"{name} | saved: {len(saved)}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    cv2.imshow("enroll", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord("s") and face_count == 1:
        aligned = recognizer.alignCrop(frame, faces[0])
        saved.append(recognizer.feature(aligned))
        print(f"Saved sample {len(saved)}")
    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

if saved:
    np.save(f"embeddings/{name}.npy", np.vstack(saved))
    print(f"Done. Saved {len(saved)} samples for {name}.")
else:
    print("Nothing saved.")