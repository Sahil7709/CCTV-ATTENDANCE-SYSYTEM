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
  const onTimeCount = rows.filter((r) => r.status !== "LATE").length;
  const lateCount = rows.filter((r) => r.status === "LATE").length;

  return (
    <section>
      <div className="page-header">
        <h1>Office Attendance</h1>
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
          <strong className="stat-value">{rows.length}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">On time</span>
          <strong className="stat-value stat-ok">{onTimeCount}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Late</span>
          <strong className="stat-value stat-late">{lateCount}</strong>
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
