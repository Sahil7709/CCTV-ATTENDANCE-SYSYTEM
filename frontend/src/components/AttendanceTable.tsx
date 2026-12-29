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
        </tr>
      </thead>
      <tbody>
        {rows.length === 0 ? (
          <tr>
            <td colSpan={5} className="empty">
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
            </tr>
          ))
        )}
      </tbody>
    </table>
  );
}
