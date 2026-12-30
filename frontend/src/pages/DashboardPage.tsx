import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ErrorBanner } from "../components/ErrorBanner";
import { RoleBadge } from "../components/RoleBadge";
import { useAuth } from "../context/useAuth";
import { api } from "../services/api";
import type { AttendanceRecord, AuditLogEntry, Employee, LeaveRecord } from "../types";

function todayIso(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(
    now.getDate(),
  ).padStart(2, "0")}`;
}

export function DashboardPage() {
  const { user, hasRole } = useAuth();
  const isAdmin = hasRole("ADMIN");
  const isHR = hasRole("HR");

  const [attendance, setAttendance] = useState<AttendanceRecord[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [leaves, setLeaves] = useState<LeaveRecord[]>([]);
  const [recentAudit, setRecentAudit] = useState<AuditLogEntry[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const today = todayIso();

    const calls: Promise<unknown>[] = [
      api.getAttendance(today, controller.signal),
      api.getEmployees(controller.signal),
      api.getLeaves(today, controller.signal),
    ];
    if (isAdmin) {
      calls.push(api.getAuditLogs("", 5, controller.signal));
    }

    Promise.all(calls)
      .then(([att, emp, lv, aud]) => {
        if (!active) return;
        setAttendance(att as AttendanceRecord[]);
        setEmployees(emp as Employee[]);
        setLeaves(lv as LeaveRecord[]);
        if (isAdmin && Array.isArray(aud)) {
          setRecentAudit(aud as AuditLogEntry[]);
        }
        setError("");
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load dashboard overview.");
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, [isAdmin]);

  const present = attendance.filter((r) => r.in_time !== null).length;
  const late = attendance.filter((r) => r.status === "LATE").length;
  const onLeave = attendance.filter(
    (r) => r.status === "ON_LEAVE" || r.status === "MEDICAL_EMERGENCY" || r.status === "HALF_DAY",
  ).length;
  const absent = attendance.filter((r) => r.status === "ABSENT").length;
  const unenrolled = employees.filter((e) => e.is_active && e.embedding_samples === 0).length;
  const pendingLeaves = leaves.filter((l) => l.status === "PENDING").length;

  return (
    <section>
      <div className="welcome-banner">
        <div>
          <h1>Welcome, {user?.full_name}</h1>
          <p>
            Today&apos;s shift: 10:00 AM–7:00 PM · Lunch 1:00–1:45 PM (grace 2:00 PM) · Tea
            4:00–4:15 PM
          </p>
        </div>
        {user && <RoleBadge role={user.role} />}
      </div>

      <ErrorBanner message={error} />

      <div className="summary-row">
        <div className="stat-card">
          <span className="stat-label">Present today</span>
          <strong className="stat-value stat-ok">{present}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Late</span>
          <strong className="stat-value stat-late">{late}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Leave / Medical</span>
          <strong className="stat-value stat-info">{onLeave}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Absent</span>
          <strong className="stat-value stat-absent">{absent}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Active employees</span>
          <strong className="stat-value">{employees.filter((e) => e.is_active).length}</strong>
        </div>
        {(isAdmin || isHR) && (
          <div className="stat-card">
            <span className="stat-label">Pending faces</span>
            <strong className="stat-value stat-late">{unenrolled}</strong>
          </div>
        )}
      </div>

      <h2>Quick Actions</h2>
      <div className="action-grid">
        <Link to="/attendance" className="action-card">
          <strong>Attendance Report</strong>
          <span>View live check-ins, break remarks, sightings timeline, and export CSV.</span>
        </Link>
        <Link to="/leaves" className="action-card">
          <strong>Leaves &amp; Permissions</strong>
          <span>
            {pendingLeaves > 0
              ? `${pendingLeaves} pending item(s) waiting for review.`
              : "Manage sick leaves, early exits, late permissions, and medical overrides."}
          </span>
        </Link>
        {(isAdmin || isHR) && (
          <>
            <Link to="/employees" className="action-card">
              <strong>Manage Employees</strong>
              <span>Add staff, edit codes/departments, or deactivate departing employees.</span>
            </Link>
            <Link to="/enroll" className="action-card">
              <strong>Enroll Face Samples</strong>
              <span>Upload 5–10 clear photos per employee for automatic CCTV recognition.</span>
            </Link>
            <Link to="/live" className="action-card">
              <strong>Live Camera View</strong>
              <span>Monitor connected DVR/webcam streams with optional face overlay.</span>
            </Link>
          </>
        )}
        {isAdmin && (
          <>
            <Link to="/users" className="action-card">
              <strong>Users &amp; RBAC</strong>
              <span>Create dashboard accounts and assign ADMIN, HR, or VIEWER roles.</span>
            </Link>
            <Link to="/audit" className="action-card">
              <strong>Audit Logs</strong>
              <span>Review sign-ins, role changes, enrollments, leave approvals, and deletions.</span>
            </Link>
          </>
        )}
      </div>

      {(isAdmin || isHR) && (
        <div className="card">
          <h2>{isAdmin ? "Admin & HR Daily Workflow" : "HR Onboarding Workflow"}</h2>
          <div className="workflow-steps">
            <div className="workflow-step">
              <strong>1. Add Employee</strong>
              <span>Create the staff record with code &amp; department on Employees.</span>
            </div>
            <div className="workflow-step">
              <strong>2. Enroll Faces</strong>
              <span>Upload 5–10 single-face photos in different lighting on Enroll.</span>
            </div>
            <div className="workflow-step">
              <strong>3. Verify Live View</strong>
              <span>Confirm green match boxes on Live View (visitors stay red Unknown).</span>
            </div>
            <div className="workflow-step">
              <strong>4. Manage Exceptions</strong>
              <span>Record leaves, early exits &amp; medical emergencies; export daily CSV.</span>
            </div>
          </div>
        </div>
      )}

      {isAdmin && recentAudit.length > 0 && (
        <div className="card">
          <h2>Recent Admin Activity</h2>
          <div className="table-wrapper" tabIndex={0} role="region" aria-label="Recent audit events">
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {recentAudit.map((entry) => (
                  <tr key={entry.id}>
                    <th scope="row">{new Date(entry.created_at).toLocaleString()}</th>
                    <td data-label="Actor">{entry.actor_email ?? "System"}</td>
                    <td data-label="Action">
                      <code>{entry.action}</code>
                    </td>
                    <td data-label="Details" className="details-cell">
                      {entry.details ?? "-"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
