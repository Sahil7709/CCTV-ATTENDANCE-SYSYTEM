import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from cctv_attendance.core.config import load_settings
from cctv_attendance.core.database import get_db
from cctv_attendance.modules.audit.service import log_event
from cctv_attendance.modules.auth.dependencies import require_roles
from cctv_attendance.modules.employees.schemas import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
    EnrollFileResult,
    EnrollResponse,
)
from cctv_attendance.modules.employees.service import (
    create_employee,
    delete_employee,
    get_employee_or_404,
    list_employees,
    update_employee,
)
from cctv_attendance.modules.face_engine.service import get_embedding_store, get_face_engine
from cctv_attendance.modules.users.models import Role, User

router = APIRouter(prefix="/employees", tags=["employees"])

_ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}


@router.get("", response_model=list[EmployeeResponse])
def get_all_employees(
    _user: User = Depends(require_roles(Role.ADMIN, Role.HR, Role.VIEWER)),
    db: Session = Depends(get_db),
):
    return list_employees(db)


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def add_employee(
    payload: EmployeeCreate,
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    return create_employee(db, payload, actor_user_id=actor.id)


@router.patch("/{employee_id}", response_model=EmployeeResponse)
def patch_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    return update_employee(db, employee_id, payload, actor_user_id=actor.id)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_employee(
    employee_id: str,
    admin: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    delete_employee(db, employee_id, actor_user_id=admin.id)


@router.delete("/{employee_id}/embeddings", status_code=status.HTTP_204_NO_CONTENT)
def remove_employee_embeddings(
    employee_id: str,
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    emp = get_employee_or_404(db, employee_id)
    deleted = get_embedding_store().delete(emp.id)
    log_event(
        db,
        actor_user_id=actor.id,
        action="employee.embeddings_delete",
        resource_type="employee",
        resource_id=emp.id,
        details=f"deleted={deleted}",
    )


@router.post("/{employee_id}/enroll", response_model=EnrollResponse)
def enroll_employee_faces(
    employee_id: str,
    files: list[UploadFile] = File(...),
    actor: User = Depends(require_roles(Role.ADMIN, Role.HR)),
    db: Session = Depends(get_db),
):
    """Sync handler runs in FastAPI's threadpool so OpenCV work doesn't block the event loop."""
    settings = load_settings()
    emp = get_employee_or_404(db, employee_id)

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload at least one image.",
        )
    if len(files) > settings.max_upload_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {settings.max_upload_files} images allowed per upload.",
        )

    engine = get_face_engine()
    store = get_embedding_store()
    samples: list[np.ndarray] = []
    results: list[EnrollFileResult] = []

    for upload in files:
        filename = (upload.filename or "upload").split("/")[-1].split("\\")[-1][:120]
        if upload.content_type and upload.content_type.lower() not in _ALLOWED_IMAGE_TYPES:
            results.append(EnrollFileResult(file=filename, status="unsupported file type"))
            continue

        data = upload.file.read(settings.max_file_bytes + 1)
        if len(data) > settings.max_file_bytes:
            results.append(EnrollFileResult(file=filename, status="file exceeds size limit"))
            continue

        embedding, status_msg = engine.extract_single_embedding(data)
        if embedding is not None:
            samples.append(embedding)
        results.append(EnrollFileResult(file=filename, status=status_msg))

    total_samples = store.sample_counts().get(emp.id, 0)
    if samples:
        total_samples = store.append(emp.id, np.vstack(samples))
        log_event(
            db,
            actor_user_id=actor.id,
            action="employee.enroll",
            resource_type="employee",
            resource_id=emp.id,
            details=f"saved={len(samples)} total={total_samples}",
        )

    return EnrollResponse(
        employee_id=emp.id,
        name=emp.name,
        saved=len(samples),
        total_samples=total_samples,
        results=results,
    )
