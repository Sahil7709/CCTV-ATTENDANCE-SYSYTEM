"""Standalone webcam face-detection test using backend/models."""

import cv2

from cctv_attendance.core.config import load_settings


def main() -> None:
    settings = load_settings()
    detector = cv2.FaceDetectorYN.create(
        str(settings.detector_model), "", (320, 320), 0.7, 0.3, 5000
    )
    cap = cv2.VideoCapture(0)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            h, w = frame.shape[:2]
            detector.setInputSize((w, h))
            _, faces = detector.detect(frame)
            if faces is not None:
                for f in faces:
                    x, y, bw, bh = f[:4].astype(int)
                    cv2.rectangle(frame, (x, y), (x + bw, y + bh), (0, 255, 0), 2)
            cv2.imshow("Face Detection Test", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
