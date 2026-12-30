import { useState } from "react";
import { api } from "../services/api";
import type { AttendanceEvent, AttendanceRecord } from "../types";

function formatTime(iso: string | null): string {
  if (!iso) return "-";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function formatDuration(minutes: number): string {
  if (minutes <= 0) return "-";
  if (minutes < 60) return `${minutes}m`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m === 0 ? `${h}h` : `${h}h ${m}m`;
}

function statusBadgeClass(status: string): string {
  switch (status) {
    case "ON_TIME":
    case "LATE_APPROVED":
      return "badge-on-time";
    case "LATE":
    case "HALF_DAY":
      return "badge-late";
    case "ON_LEAVE":
      return "badge-leave";
    case "MEDICAL_EMERGENCY":
      return "badge-medical";
    case "ABSENT":
      return "badge-absent";
    default:
      return "badge-viewer";
  }
}

export function AttendanceTable({ rows }: { rows: AttendanceRecord[] }) {
  const [expandedKey, setExpandedKey] = useState<string | null>(null);
  const [eventsMap, setEventsMap] = useState<Record<string, AttendanceEvent[]>>({});

  async function toggleEvents(row: AttendanceRecord) {
    const key = `${row.employee_id}:${row.date}`;
    if (expandedKey === key) {
      setExpandedKey(null);
      return;
    }
    setExpandedKey(key);
    if (!eventsMap[key]) {
      try {
        const events = await api.getAttendanceEvents(row.employee_id, row.date);
        setEventsMap((prev) => ({ ...prev, [key]: events }));
      } catch {
        setEventsMap((prev) => ({ ...prev, [key]: [] }));
      }
    }
  }

  return (
    <div className="table-wrapper" tabIndex={0} role="region" aria-label="Daily attendance records">
      <table>
        <thead>
          <tr>
            <th>Employee</th>
            <th>Code</th>
            <th>In time</th>
            <th>Last seen</th>
            <th>Duration</th>
            <th>Status &amp; Remarks</th>
            <th>Sightings</th>
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={7} className="empty">
                No active employees found
              </td>
            </tr>
          ) : (
            rows.map((r) => {
              const key = `${r.employee_id}:${r.date}`;
              const isExpanded = expandedKey === key;
              const events = eventsMap[key] ?? [];
              return (
                <tr key={key}>
                  <th scope="row">
                    <div>{r.name}</div>
                    {r.department && <div className="sub-text">{r.department}</div>}
                  </th>
                  <td data-label="Code">{r.employee_code ?? "-"}</td>
                  <td data-label="In time">{formatTime(r.in_time)}</td>
                  <td data-label="Last seen">{formatTime(r.last_seen)}</td>
                  <td data-label="Duration">{formatDuration(r.duration_minutes)}</td>
                  <td data-label="Status">
                    <div>
                      <div className="remarks-wrap">
                        <span className={`badge ${statusBadgeClass(r.status)}`}>
                          {r.status.replaceAll("_", " ")}
                        </span>
                        {r.remarks.map((rem) => (
                          <span
                            key={rem}
                            className={`badge ${
                              rem.includes("APPROVED") ? "badge-on-time" : "badge-remark"
                            }`}
                          >
                            {rem.replaceAll("_", " ")}
                          </span>
                        ))}
                      </div>
                      {r.permission_note && <div className="sub-text">{r.permission_note}</div>}
                    </div>
                  </td>
                  <td data-label="Sightings">
                    <div>
                      {r.event_count > 0 ? (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => toggleEvents(r)}
                        >
                          {isExpanded ? "Hide" : `${r.event_count} event(s)`}
                        </button>
                      ) : (
                        "-"
                      )}
                      {isExpanded && (
                        <ul className="event-list">
                          {events.length === 0 ? (
                            <li>No event timestamps recorded</li>
                          ) : (
                            events.map((ev) => (
                              <li key={ev.id}>
                                {formatTime(ev.event_time)}
                                {ev.camera_name ? ` — ${ev.camera_name}` : ""}
                              </li>
                            ))
                          )}
                        </ul>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}
