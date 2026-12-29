"""Convert a directory of .jpg/.png frames into an .mp4 video file."""

import argparse
import sys
from pathlib import Path

import cv2


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert image frames to MP4.")
    parser.add_argument("folder", type=Path, help="Folder containing .jpg or .png frames")
    parser.add_argument("output", nargs="?", type=Path, default=Path("test1.mp4"))
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    files = sorted(
        list(args.folder.rglob("*.jpg")) + list(args.folder.rglob("*.png"))
    )
    if not files:
        print(f"No images found in {args.folder}")
        return 1

    first = cv2.imread(str(files[0]))
    if first is None:
        print(f"Could not read first image: {files[0]}")
        return 1

    h, w = first.shape[:2]
    writer = cv2.VideoWriter(str(args.output), cv2.VideoWriter_fourcc(*"mp4v"), args.fps, (w, h))
    written = 0
    for path in files:
        img = cv2.imread(str(path))
        if img is None:
            continue
        if img.shape[:2] != (h, w):
            img = cv2.resize(img, (w, h))
        writer.write(img)
        written += 1
    writer.release()
    print(f"Wrote {written} frames to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
