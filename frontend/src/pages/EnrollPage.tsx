import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { api } from "../services/api";
import type { Employee, EnrollResponse } from "../types";

export function EnrollPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [employeeId, setEmployeeId] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [inputKey, setInputKey] = useState(0);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<EnrollResponse | null>(null);
  const [error, setError] = useState("");

  const refreshEmployees = useCallback(async () => {
    try {
      const data = await api.getEmployees();
      if (!Array.isArray(data)) throw new Error("Unexpected response from API.");
      setEmployees(data);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load employees.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    api
      .getEmployees(controller.signal)
      .then((data) => {
        if (!active) return;
        if (!Array.isArray(data)) throw new Error("Unexpected response from API.");
        setEmployees(data);
        setError("");
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load employees.");
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!employeeId || files.length === 0) {
      setError("Select an employee and choose at least one photo.");
      return;
    }
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const data = await api.enrollEmployee(employeeId, files);
      setResult(data);
      setFiles([]);
      setInputKey((k) => k + 1);
      await refreshEmployees();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Enrollment failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleClearEmbeddings(emp: Employee) {
    if (!window.confirm(`Remove all face embeddings for ${emp.name}?`)) return;
    setError("");
    try {
      await api.deleteEmployeeEmbeddings(emp.id);
      await refreshEmployees();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to clear embeddings.");
    }
  }

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Enroll Employee Faces</h1>
          <p className="sub-text">
            Embeddings are stored securely by employee UUID and auto-reload every 30 seconds.
          </p>
        </div>
      </div>

      <ErrorBanner message={error} />

      <form className="card" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="employee-select">Employee</label>
          <select
            id="employee-select"
            value={employeeId}
            onChange={(e) => setEmployeeId(e.target.value)}
            required
          >
            <option value="">-- Select an employee --</option>
            {employees.map((emp) => (
              <option key={emp.id} value={emp.id}>
                {emp.name} {emp.employee_code ? `(${emp.employee_code})` : ""} —{" "}
                {emp.embedding_samples} sample(s)
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="face-files">Photos (max 10, JPEG/PNG/WEBP, 5 MB each)</label>
          <input
            id="face-files"
            key={inputKey}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            multiple
            onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
          />
          <p className="hint" style={{ margin: "6px 0 0" }}>
            Use 5–10 clear single-face photos: front, slightly left/right, slightly up/down,
            normal office lighting, with &amp; without glasses.
          </p>
        </div>

        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? "Processing..." : `Upload ${files.length} photo(s)`}
        </button>
      </form>

      {result && (
        <div className="card">
          <div className="success-banner">
            <strong>{result.name}</strong>: {result.saved} photo(s) accepted — total samples now{" "}
            {result.total_samples}.
          </div>
          <ul className="event-list">
            {result.results.map((r, idx) => (
              <li key={`${r.file}-${idx}`}>
                <strong>{r.file}</strong>: {r.status}
              </li>
            ))}
          </ul>
        </div>
      )}

      <h2>Enrolled Samples</h2>
      <div className="table-wrapper" tabIndex={0} role="region" aria-label="Enrolled face samples">
        <table>
          <thead>
            <tr>
              <th>Employee</th>
              <th>Code</th>
              <th>Samples</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {employees.length === 0 ? (
              <tr>
                <td colSpan={4} className="empty">
                  Add employees first on the Employees page
                </td>
              </tr>
            ) : (
              employees.map((emp) => (
                <tr key={emp.id}>
                  <th scope="row">{emp.name}</th>
                  <td data-label="Code">{emp.employee_code ?? "-"}</td>
                  <td data-label="Samples">
                    <span
                      className={`badge ${
                        emp.embedding_samples > 0 ? "badge-on-time" : "badge-late"
                      }`}
                    >
                      {emp.embedding_samples} sample(s)
                    </span>
                  </td>
                  <td data-label="Actions">
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      disabled={emp.embedding_samples === 0}
                      onClick={() => handleClearEmbeddings(emp)}
                    >
                      Clear faces
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
