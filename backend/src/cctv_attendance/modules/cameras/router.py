from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.cameras.manager import camera_manager
from cctv_attendance.modules.cameras.schemas import CameraInfo
from cctv_attendance.modules.users.models import Role, User

router = APIRouter(prefix="/cameras", tags=["cameras"])


@router.get("", response_model=list[CameraInfo])
def list_cameras(
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR)),
):
    """Return configured cameras without exposing RTSP URLs, IPs, or credentials."""
    return [CameraInfo(**c) for c in camera_manager.list_cameras()]


@router.get("/{camera_id}/snapshot")
def camera_snapshot(
    camera_id: int,
    overlay: bool = Query(default=True),
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR)),
):
    """Return a single JPEG frame fetched using Bearer auth (no token in query string)."""
    jpeg, exists = camera_manager.get_snapshot_jpeg(camera_id, overlay=overlay)
    if not exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found.")
    if jpeg is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Camera stream is connecting or unavailable.",
        )
    return Response(
        content=jpeg,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )
