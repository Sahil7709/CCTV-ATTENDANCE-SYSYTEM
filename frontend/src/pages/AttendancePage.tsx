import { useEffect, useState } from "react";
import { AttendanceTable } from "../components/AttendanceTable";
import { ErrorBanner } from "../components/ErrorBanner";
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
  const [date, setDate] = useState(todayIsoDate);
  const [loadedDate, setLoadedDate] = useState<string | null>(null);
  const [rows, setRows] = useState<AttendanceRecord[]>([]);
  const [error, setError] = useState("");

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

  const loading = loadedDate !== date;

  return (
    <section>
      <div className="page-header">
        <h1>Office Attendance</h1>
        <input
          type="date"
          aria-label="Attendance date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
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
