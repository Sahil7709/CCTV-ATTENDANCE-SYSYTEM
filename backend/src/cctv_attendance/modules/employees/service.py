from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cctv_attendance.modules.audit.service import log_event
from cctv_attendance.modules.employees.models import Employee
from cctv_attendance.modules.employees.schemas import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
)
from cctv_attendance.modules.face_engine.service import get_embedding_store


def _to_response(emp: Employee, counts: dict[str, int]) -> EmployeeResponse:
    return EmployeeResponse(
        id=emp.id,
        employee_code=emp.employee_code,
        name=emp.name,
        department=emp.department,
        is_active=emp.is_active,
        embedding_samples=counts.get(emp.id, 0),
        created_at=emp.created_at,
    )


def list_employees(db: Session) -> list[EmployeeResponse]:
    counts = get_embedding_store().sample_counts()
    rows = db.execute(select(Employee).order_by(Employee.name.asc())).scalars().all()
    return [_to_response(emp, counts) for emp in rows]


def get_employee_or_404(db: Session, employee_id: str) -> Employee:
    emp = db.execute(select(Employee).where(Employee.id == employee_id)).scalar_one_or_none()
    if emp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
    return emp


def create_employee(db: Session, payload: EmployeeCreate, actor_user_id: str) -> EmployeeResponse:
    if payload.employee_code:
        existing = db.execute(
            select(Employee).where(Employee.employee_code == payload.employee_code)
        ).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An employee with this employee code already exists.",
            )

    emp = Employee(
        name=payload.name,
        employee_code=payload.employee_code,
        department=payload.department,
        is_active=True,
    )
    db.add(emp)
    db.flush()
    log_event(
        db,
        actor_user_id=actor_user_id,
        action="employee.create",
        resource_type="employee",
        resource_id=emp.id,
        details=f"name={emp.name} code={emp.employee_code}",
    )
    return _to_response(emp, {})


def update_employee(
    db: Session,
    employee_id: str,
    payload: EmployeeUpdate,
    actor_user_id: str,
) -> EmployeeResponse:
    emp = get_employee_or_404(db, employee_id)
    if payload.employee_code is not None and payload.employee_code != emp.employee_code:
        conflict = db.execute(
            select(Employee).where(Employee.employee_code == payload.employee_code)
        ).scalar_one_or_none()
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An employee with this employee code already exists.",
            )
        emp.employee_code = payload.employee_code or None
    if payload.name is not None:
        emp.name = payload.name.strip()
    if payload.department is not None:
        emp.department = payload.department.strip() or None
    if payload.is_active is not None:
        emp.is_active = payload.is_active

    db.flush()
    log_event(
        db,
        actor_user_id=actor_user_id,
        action="employee.update",
        resource_type="employee",
        resource_id=emp.id,
        details=f"is_active={emp.is_active}",
    )
    counts = get_embedding_store().sample_counts()
    return _to_response(emp, counts)


def delete_employee(db: Session, employee_id: str, actor_user_id: str) -> None:
    emp = get_employee_or_404(db, employee_id)
    get_embedding_store().delete(emp.id)
    log_event(
        db,
        actor_user_id=actor_user_id,
        action="employee.delete",
        resource_type="employee",
        resource_id=emp.id,
        details=f"name={emp.name}",
    )
    db.delete(emp)
    db.flush()
