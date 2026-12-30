import type { AttendanceRecord } from "../types";

function formatTime(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function formatDuration(minutes: number): string {
  if (minutes < 60) return `${minutes}m`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m === 0 ? `${h}h` : `${h}h ${m}m`;
}

export function AttendanceTable({ rows }: { rows: AttendanceRecord[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Name</th>
          <th>Code</th>
          <th>Department</th>
          <th>In time</th>
          <th>Last seen</th>
          <th>Duration</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {rows.length === 0 ? (
          <tr>
            <td colSpan={7} className="empty">
              No attendance records for this date
            </td>
          </tr>
        ) : (
          rows.map((r) => (
            <tr key={r.id}>
              <td>{r.name}</td>
              <td>{r.employee_code ?? "-"}</td>
              <td>{r.department ?? "-"}</td>
              <td>{formatTime(r.in_time)}</td>
              <td>{formatTime(r.last_seen)}</td>
              <td>{formatDuration(r.duration_minutes)}</td>
              <td>
                <span className={`badge ${r.status === "LATE" ? "badge-late" : "badge-on-time"}`}>
                  {r.status === "LATE" ? "LATE" : "ON TIME"}
                </span>
              </td>
            </tr>
          ))
        )}
      </tbody>
    </table>
  );
}
