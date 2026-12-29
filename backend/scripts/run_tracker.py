"""CLI entry point for the multi-camera CCTV attendance tracker."""

from cctv_attendance.worker.tracker import run_tracker

if __name__ == "__main__":
    run_tracker()
