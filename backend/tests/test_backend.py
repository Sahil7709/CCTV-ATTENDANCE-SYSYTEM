import datetime as dt
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
from fastapi import HTTPException

from cctv_attendance.core.database import dispose_engine, init_db, session_scope
from cctv_attendance.core.security import (
    SlidingWindowRateLimiter,
    create_access_token,
    decode_access_token,
    hash_password,
    validate_safe_id,
    verify_password,
)
from cctv_attendance.modules.attendance.service import (
    build_attendance_csv,
    get_attendance_by_date,
    get_employee_events,
    mark_seen_by_employee_id,
)
from cctv_attendance.modules.audit.models import AuditLog
from cctv_attendance.modules.cameras.manager import CameraStreamManager
from cctv_attendance.modules.employees.schemas import EmployeeCreate
from cctv_attendance.modules.employees.service import create_employee, delete_employee
from cctv_attendance.modules.face_engine.storage import EmbeddingStore
from cctv_attendance.modules.leaves.models import LeaveStatus, LeaveType
from cctv_attendance.modules.leaves.schemas import LeaveCreate
from cctv_attendance.modules.leaves.service import create_leave
from cctv_attendance.modules.users.models import Role
from cctv_attendance.modules.users.schemas import UserCreate, UserRoleUpdate
from cctv_attendance.modules.users.service import create_user, update_user_role


class BackendCoreTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._env_backup = {
            k: os.environ.get(k)
            for k in ("DATABASE_URL", "DB_PASSWORD", "JWT_SECRET_KEY", "EMBEDDINGS_DIR")
        }
        db_path = Path(self._tmpdir.name) / "test.db"
        self._emb_dir = Path(self._tmpdir.name) / "embeddings"
        os.environ["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
        os.environ.pop("DB_PASSWORD", None)
        os.environ["JWT_SECRET_KEY"] = "x" * 48
        os.environ["EMBEDDINGS_DIR"] = str(self._emb_dir)
        dispose_engine()
        init_db()

    def tearDown(self):
        dispose_engine()
        for k, v in self._env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmpdir.cleanup()

    def test_password_hash_and_jwt(self):
        pw_hash = hash_password("StrongPass123!")
        self.assertTrue(verify_password("StrongPass123!", pw_hash))
        self.assertFalse(verify_password("WrongPass!", pw_hash))

        token, expires_in = create_access_token("u-1", Role.ADMIN.value, "admin@example.com")
        self.assertGreater(expires_in, 0)
        claims = decode_access_token(token)
        self.assertEqual(claims["sub"], "u-1")
        self.assertEqual(claims["role"], "ADMIN")

    def test_rate_limiter_blocks_after_threshold(self):
        limiter = SlidingWindowRateLimiter()
        self.assertTrue(limiter.allow("ip1", max_requests=2, window_seconds=60))
        self.assertTrue(limiter.allow("ip1", max_requests=2, window_seconds=60))
        self.assertFalse(limiter.allow("ip1", max_requests=2, window_seconds=60))
        self.assertTrue(limiter.allow("ip2", max_requests=2, window_seconds=60))

    def test_embedding_store_safe_ids_and_vector_load(self):
        store = EmbeddingStore(self._emb_dir)
        with self.assertRaises(ValueError):
            validate_safe_id("../escape")
        with self.assertRaises(ValueError):
            store.append("bad/id", np.ones((1, 4), dtype=np.float32))

        count1 = store.append("emp-1", np.array([[3.0, 4.0]], dtype=np.float32))
        count2 = store.append("emp-1", np.array([[0.0, 5.0]], dtype=np.float32))
        self.assertEqual(count1, 1)
        self.assertEqual(count2, 2)
        self.assertEqual(store.sample_counts(), {"emp-1": 2})

        labels, mat = store.load_all_normalized()
        self.assertEqual(labels, ["emp-1", "emp-1"])
        assert mat is not None
        self.assertAlmostEqual(float(np.linalg.norm(mat[0])), 1.0, places=5)
        self.assertTrue(store.delete("emp-1"))
        self.assertFalse(store.delete("emp-1"))

    def test_users_employees_attendance_and_audit(self):
        with session_scope() as session:
            admin = create_user(
                session,
                UserCreate(
                    email="admin@example.com",
                    full_name="Admin User",
                    password="StrongPassword1!",
                    role=Role.ADMIN,
                ),
            )
            viewer = create_user(
                session,
                UserCreate(
                    email="viewer@example.com",
                    full_name="Viewer User",
                    password="StrongPassword1!",
                    role=Role.VIEWER,
                ),
                actor_user_id=admin.id,
            )

            # Admin cannot demote self.
            with self.assertRaises(HTTPException) as ctx:
                update_user_role(session, admin.id, UserRoleUpdate(role=Role.VIEWER), admin)
            self.assertEqual(ctx.exception.status_code, 400)

            updated = update_user_role(session, viewer.id, UserRoleUpdate(role=Role.HR), admin)
            self.assertEqual(updated.role, Role.HR)

            emp = create_employee(
                session,
                EmployeeCreate(name="Alice Smith", employee_code="EMP-100", department="Eng"),
                actor_user_id=admin.id,
            )

            t1 = dt.datetime(2026, 12, 21, 10, 10, 0)
            t2 = dt.datetime(2026, 12, 21, 19, 5, 0)
            mark_seen_by_employee_id(session, emp.id, t1, camera_name="Entrance A1")
            mark_seen_by_employee_id(session, emp.id, t2, camera_name="Entrance A1")

            records = get_attendance_by_date(
                session,
                t1.date(),
                now_dt=dt.datetime(2026, 12, 21, 20, 0, 0),
            )
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].name, "Alice Smith")
            self.assertEqual(records[0].in_time, t1)
            self.assertEqual(records[0].last_seen, t2)
            self.assertEqual(records[0].duration_minutes, 535)
            self.assertEqual(records[0].status, "ON_TIME")
            self.assertEqual(records[0].event_count, 2)
            # Eating lunch inside office triggers no false LATE_LUNCH remark.
            self.assertEqual(records[0].remarks, [])

            late_emp = create_employee(
                session,
                EmployeeCreate(name="=SUM(A1)", employee_code="+EMP", department="@Ops"),
                actor_user_id=admin.id,
            )
            mark_seen_by_employee_id(
                session, late_emp.id, dt.datetime(2026, 12, 21, 10, 20, 0), camera_name="A1"
            )
            # Rapid duplicate within gap should not add a second event.
            mark_seen_by_employee_id(
                session, late_emp.id, dt.datetime(2026, 12, 21, 10, 21, 0), camera_name="A1"
            )
            # Late lunch return after 14:00 and late tea return after 16:15.
            mark_seen_by_employee_id(
                session, late_emp.id, dt.datetime(2026, 12, 21, 14, 10, 0), camera_name="A1"
            )
            mark_seen_by_employee_id(
                session, late_emp.id, dt.datetime(2026, 12, 21, 16, 22, 0), camera_name="A1"
            )
            self.assertEqual(len(get_employee_events(session, late_emp.id, t1.date())), 3)

            csv_out = build_attendance_csv(
                get_attendance_by_date(
                    session, t1.date(), now_dt=dt.datetime(2026, 12, 21, 20, 0, 0)
                )
            )
            self.assertIn("'=SUM(A1)", csv_out)
            self.assertIn("'+EMP", csv_out)
            self.assertIn("'@Ops", csv_out)
            self.assertIn("LATE_LUNCH", csv_out)
            self.assertIn("LATE_TEA", csv_out)
            self.assertIn("EARLY_EXIT", csv_out)

            # HR approves early exit permission & medical emergency for separate employees.
            leave_emp = create_employee(
                session, EmployeeCreate(name="Bob Leave"), actor_user_id=updated.id
            )
            create_leave(
                session,
                LeaveCreate(
                    employee_id=leave_emp.id,
                    leave_type=LeaveType.SICK,
                    start_date=t1.date(),
                    end_date=t1.date(),
                    reason="Fever",
                    status=LeaveStatus.APPROVED,
                ),
                actor=updated,
            )
            create_leave(
                session,
                LeaveCreate(
                    employee_id=late_emp.id,
                    leave_type=LeaveType.EARLY_EXIT_PERMISSION,
                    start_date=t1.date(),
                    end_date=t1.date(),
                    permitted_time="16:30",
                    reason="Doctor visit",
                    status=LeaveStatus.APPROVED,
                ),
                actor=updated,
            )
            day_after = get_attendance_by_date(
                session, t1.date(), now_dt=dt.datetime(2026, 12, 21, 20, 0, 0)
            )
            by_name = {r.name: r for r in day_after}
            self.assertEqual(by_name["Bob Leave"].status, "ON_LEAVE")
            self.assertIn("EARLY_EXIT_APPROVED", by_name["=SUM(A1)"].remarks)

            delete_employee(session, emp.id, actor_user_id=admin.id)
            delete_employee(session, late_emp.id, actor_user_id=admin.id)
            delete_employee(session, leave_emp.id, actor_user_id=admin.id)
            self.assertEqual(get_attendance_by_date(session, t1.date()), [])

            logs = session.query(AuditLog).all()
            self.assertGreaterEqual(len(logs), 4)

    def test_camera_manager_hides_rtsp_credentials(self):
        old_sources = os.environ.get("CAMERA_SOURCES")
        old_names = os.environ.get("CAMERA_NAMES")
        try:
            os.environ["CAMERA_SOURCES"] = "rtsp://secretuser:secretpass@10.0.0.5:554/stream"
            os.environ["CAMERA_NAMES"] = "Secret Cam"
            mgr = CameraStreamManager()
            cams = mgr.list_cameras()
            self.assertEqual(len(cams), 1)
            self.assertEqual(cams[0]["name"], "Secret Cam")
            self.assertEqual(cams[0]["source_type"], "rtsp")
            serialized = str(cams[0])
            self.assertNotIn("secretpass", serialized)
            self.assertNotIn("secretuser", serialized)
            self.assertNotIn("10.0.0.5", serialized)
            jpeg, exists = mgr.get_snapshot_jpeg(99)
            self.assertIsNone(jpeg)
            self.assertFalse(exists)
            mgr.stop_all()
        finally:
            if old_sources is None:
                os.environ.pop("CAMERA_SOURCES", None)
            else:
                os.environ["CAMERA_SOURCES"] = old_sources
            if old_names is None:
                os.environ.pop("CAMERA_NAMES", None)
            else:
                os.environ["CAMERA_NAMES"] = old_names


if __name__ == "__main__":
    unittest.main()
