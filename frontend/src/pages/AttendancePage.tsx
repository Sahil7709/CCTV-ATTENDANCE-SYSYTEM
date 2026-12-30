import { useEffect, useState } from "react";
import { AttendanceTable } from "../components/AttendanceTable";
import { ErrorBanner } from "../components/ErrorBanner";
import { useAuth } from "../context/useAuth";
import { api } from "../services/api";
import type { AttendanceRecord } from "../types";

function todayIsoDate(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function AttendancePage() {
  const { hasRole } = useAuth();
  const canExport = hasRole("ADMIN", "HR");

  const [date, setDate] = useState(todayIsoDate);
  const [loadedDate, setLoadedDate] = useState<string | null>(null);
  const [rows, setRows] = useState<AttendanceRecord[]>([]);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    let active = true;
    let controller = new AbortController();

    const fetchRows = () => {
      controller.abort();
      controller = new AbortController();
      api
        .getAttendance(date, controller.signal)
        .then((data) => {
          if (!active) return;
          if (!Array.isArray(data)) {
            throw new Error("Unexpected response from API.");
          }
          setRows(data);
          setError("");
          setLoadedDate(date);
        })
        .catch((err: unknown) => {
          if (!active) return;
          if (err instanceof DOMException && err.name === "AbortError") return;
          setError(err instanceof Error ? err.message : "Failed to load attendance.");
          setLoadedDate(date);
        });
    };

    fetchRows();
    const timer = window.setInterval(fetchRows, 5000);
    return () => {
      active = false;
      controller.abort();
      window.clearInterval(timer);
    };
  }, [date]);

  async function handleExport() {
    setExporting(true);
    setError("");
    try {
      const blob = await api.exportAttendanceCsv(date);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `attendance-${date}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export CSV.");
    } finally {
      setExporting(false);
    }
  }

  const loading = loadedDate !== date;
  const presentCount = rows.filter((r) => r.in_time !== null).length;
  const lateCount = rows.filter((r) => r.status === "LATE").length;
  const leaveCount = rows.filter(
    (r) => r.status === "ON_LEAVE" || r.status === "MEDICAL_EMERGENCY" || r.status === "HALF_DAY",
  ).length;
  const absentCount = rows.filter((r) => r.status === "ABSENT").length;

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Office Attendance</h1>
          <p className="sub-text">
            Shift: 10:00 AM–7:00 PM (grace 10:15) · Lunch: 1:00–1:45 PM (grace 2:00) · Tea:
            4:00–4:15 PM
          </p>
        </div>
        <div className="controls-bar">
          <input
            type="date"
            aria-label="Attendance date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
          {canExport && (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={exporting}
              onClick={handleExport}
            >
              {exporting ? "Exporting..." : "Download CSV"}
            </button>
          )}
        </div>
      </div>

      <div className="summary-row">
        <div className="stat-card">
          <span className="stat-label">Present</span>
          <strong className="stat-value stat-ok">{presentCount}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Late</span>
          <strong className="stat-value stat-late">{lateCount}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Leave / Medical</span>
          <strong className="stat-value">{leaveCount}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Absent</span>
          <strong className="stat-value stat-absent">{absentCount}</strong>
        </div>
      </div>

      <ErrorBanner message={error} />
      {loading ? (
        <p className="muted">Loading attendance...</p>
      ) : (
        <AttendanceTable rows={rows} />
      )}
    </section>
  );
}
