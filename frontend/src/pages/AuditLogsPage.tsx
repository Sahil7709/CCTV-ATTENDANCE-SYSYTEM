import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { api } from "../services/api";
import type { AuditLogEntry } from "../types";

const ACTION_OPTIONS = [
  "",
  "auth.login_success",
  "auth.login_failed",
  "user.create",
  "user.update_role",
  "employee.create",
  "employee.update",
  "employee.delete",
  "employee.enroll",
  "employee.embeddings_delete",
];

function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

export function AuditLogsPage() {
  const [actionFilter, setActionFilter] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    api
      .getAuditLogs(actionFilter, 100, controller.signal)
      .then((data) => {
        if (!active) return;
        if (!Array.isArray(data)) throw new Error("Unexpected response from API.");
        setLogs(data);
        setError("");
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load audit logs.");
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [actionFilter, reloadKey]);

  return (
    <section>
      <div className="page-header">
        <h1>Audit Logs</h1>
        <div className="controls-bar">
          <select
            aria-label="Filter by action"
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
          >
            <option value="">All actions</option>
            {ACTION_OPTIONS.filter(Boolean).map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => setReloadKey((k) => k + 1)}
          >
            Refresh
          </button>
        </div>
      </div>

      <ErrorBanner message={error} />

      <table>
        <thead>
          <tr>
            <th>Time</th>
            <th>Actor</th>
            <th>Action</th>
            <th>Resource</th>
            <th>Details</th>
          </tr>
        </thead>
        <tbody>
          {logs.length === 0 ? (
            <tr>
              <td colSpan={5} className="empty">
                No audit events found
              </td>
            </tr>
          ) : (
            logs.map((entry) => (
              <tr key={entry.id}>
                <td>{formatDateTime(entry.created_at)}</td>
                <td>{entry.actor_email ?? "System / Unauthenticated"}</td>
                <td>
                  <code>{entry.action}</code>
                </td>
                <td>{entry.resource_type}</td>
                <td className="details-cell">{entry.details ?? "-"}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </section>
  );
}
