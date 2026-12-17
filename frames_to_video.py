import glob
import sys

import cv2

folder = sys.argv[1]  # folder that contains the frame images
out = sys.argv[2] if len(sys.argv) > 2 else "test1.mp4"

files = sorted(
    glob.glob(folder + "/**/*.jpg", recursive=True)
    + glob.glob(folder + "/**/*.png", recursive=True)
)
if not files:
    print("No images found in", folder)
    sys.exit(1)

h, w = cv2.imread(files[0]).shape[:2]
writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), 30, (w, h))
for f in files:
    writer.write(cv2.imread(f))
writer.release()
print(f"Wrote {len(files)} frames to {out}")