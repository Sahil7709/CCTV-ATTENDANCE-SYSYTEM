import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { useAuth } from "../context/useAuth";
import { api } from "../services/api";
import type { Employee, LeaveRecord, LeaveStatus, LeaveType } from "../types";

const LEAVE_TYPES: { value: LeaveType; label: string }[] = [
  { value: "CASUAL", label: "Casual Leave (Full Day)" },
  { value: "SICK", label: "Sick Leave (Full Day)" },
  { value: "MEDICAL_EMERGENCY", label: "Medical Emergency Override" },
  { value: "HALF_DAY", label: "Half Day" },
  { value: "UNPAID", label: "Unpaid Leave" },
  { value: "EARLY_EXIT_PERMISSION", label: "Early Exit Permission" },
  { value: "LATE_ARRIVAL_PERMISSION", label: "Late Arrival Permission" },
];

function todayIso(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(
    now.getDate(),
  ).padStart(2, "0")}`;
}

export function LeavesPage() {
  const { hasRole } = useAuth();
  const canManage = hasRole("ADMIN", "HR");

  const [employees, setEmployees] = useState<Employee[]>([]);
  const [leaves, setLeaves] = useState<LeaveRecord[]>([]);
  const [statusFilter, setStatusFilter] = useState<"ALL" | LeaveStatus>("ALL");
  const [employeeId, setEmployeeId] = useState("");
  const [leaveType, setLeaveType] = useState<LeaveType>("CASUAL");
  const [startDate, setStartDate] = useState(todayIso);
  const [endDate, setEndDate] = useState(todayIso);
  const [permittedTime, setPermittedTime] = useState("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [empData, leaveData] = await Promise.all([api.getEmployees(), api.getLeaves()]);
      setEmployees(empData);
      setLeaves(leaveData);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load leaves.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    Promise.all([api.getEmployees(controller.signal), api.getLeaves(undefined, controller.signal)])
      .then(([empData, leaveData]) => {
        if (!active) return;
        setEmployees(empData);
        setLeaves(leaveData);
        setError("");
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load leaves.");
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, []);

  const filtered = useMemo(
    () => leaves.filter((lv) => statusFilter === "ALL" || lv.status === statusFilter),
    [leaves, statusFilter],
  );

  const showTimeInput =
    leaveType === "EARLY_EXIT_PERMISSION" || leaveType === "LATE_ARRIVAL_PERMISSION";

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!employeeId) {
      setError("Please select an employee.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api.createLeave({
        employee_id: employeeId,
        leave_type: leaveType,
        start_date: startDate,
        end_date: endDate,
        permitted_time: showTimeInput && permittedTime ? permittedTime : null,
        reason: reason.trim() || null,
        status: "APPROVED",
      });
      setReason("");
      setPermittedTime("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save leave/permission.");
    } finally {
      setBusy(false);
    }
  }

  async function handleStatus(leaveId: string, nextStatus: LeaveStatus) {
    setError("");
    try {
      await api.updateLeaveStatus(leaveId, nextStatus);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update status.");
    }
  }

  async function handleDelete(leaveId: string) {
    if (!window.confirm("Delete this leave/permission entry?")) return;
    setError("");
    try {
      await api.deleteLeave(leaveId);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete record.");
    }
  }

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Leaves &amp; Permissions</h1>
          <p className="sub-text">
            Approved entries override automatic absence/late/early-exit flags and are audited.
          </p>
        </div>
        <div className="controls-bar">
          <select
            aria-label="Filter leaves by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as "ALL" | LeaveStatus)}
          >
            <option value="ALL">All statuses</option>
            <option value="APPROVED">Approved</option>
            <option value="PENDING">Pending</option>
            <option value="REJECTED">Rejected</option>
          </select>
        </div>
      </div>

      <ErrorBanner message={error} />

      {canManage && (
        <form className="card form-grid" onSubmit={handleCreate}>
          <div>
            <label htmlFor="lv-emp">Employee</label>
            <select
              id="lv-emp"
              value={employeeId}
              onChange={(e) => setEmployeeId(e.target.value)}
              required
            >
              <option value="">-- Select employee --</option>
              {employees.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.name} {emp.employee_code ? `(${emp.employee_code})` : ""}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="lv-type">Type</label>
            <select
              id="lv-type"
              value={leaveType}
              onChange={(e) => setLeaveType(e.target.value as LeaveType)}
            >
              {LEAVE_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="lv-start">Start date</label>
            <input
              id="lv-start"
              type="date"
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value);
                if (e.target.value > endDate) setEndDate(e.target.value);
              }}
              required
            />
          </div>
          <div>
            <label htmlFor="lv-end">End date</label>
            <input
              id="lv-end"
              type="date"
              value={endDate}
              min={startDate}
              onChange={(e) => setEndDate(e.target.value)}
              required
            />
          </div>
          {showTimeInput && (
            <div>
              <label htmlFor="lv-time">Approved time (HH:MM)</label>
              <input
                id="lv-time"
                type="time"
                value={permittedTime}
                onChange={(e) => setPermittedTime(e.target.value)}
              />
            </div>
          )}
          <div>
            <label htmlFor="lv-reason">Reason / Note</label>
            <input
              id="lv-reason"
              type="text"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. Fever, doctor visit"
            />
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={busy}>
              {busy ? "Saving..." : "Save & Approve"}
            </button>
          </div>
        </form>
      )}

      <div className="table-wrapper" tabIndex={0} role="region" aria-label="Leaves and permissions">
        <table>
          <thead>
            <tr>
              <th>Employee</th>
              <th>Type</th>
              <th>Dates</th>
              <th>Reason</th>
              <th>Status</th>
              <th>Approved by</th>
              {canManage && <th>Actions</th>}
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={canManage ? 7 : 6} className="empty">
                  No leaves or permissions found
                </td>
              </tr>
            ) : (
              filtered.map((lv) => (
                <tr key={lv.id}>
                  <th scope="row">{lv.employee_name}</th>
                  <td data-label="Type">
                    <div>
                      <div>{lv.leave_type.replaceAll("_", " ")}</div>
                      {lv.permitted_time && (
                        <div className="sub-text">Time: {lv.permitted_time}</div>
                      )}
                    </div>
                  </td>
                  <td data-label="Dates">
                    {lv.start_date === lv.end_date
                      ? lv.start_date
                      : `${lv.start_date} to ${lv.end_date}`}
                  </td>
                  <td data-label="Reason" className="details-cell">
                    {lv.reason ?? "-"}
                  </td>
                  <td data-label="Status">
                    <span
                      className={`badge ${
                        lv.status === "APPROVED"
                          ? "badge-on-time"
                          : lv.status === "REJECTED"
                            ? "badge-absent"
                            : "badge-late"
                      }`}
                    >
                      {lv.status}
                    </span>
                  </td>
                  <td data-label="Approved by">{lv.approved_by_email ?? "-"}</td>
                  {canManage && (
                    <td data-label="Actions">
                      <div className="row-actions">
                        {lv.status !== "APPROVED" && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleStatus(lv.id, "APPROVED")}
                          >
                            Approve
                          </button>
                        )}
                        {lv.status !== "REJECTED" && (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleStatus(lv.id, "REJECTED")}
                          >
                            Reject
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => handleDelete(lv.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
