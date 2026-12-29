import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { useAuth } from "../context/useAuth";
import { api } from "../services/api";
import type { Employee } from "../types";

export function EmployeesPage() {
  const { hasRole } = useAuth();
  const canManage = hasRole("ADMIN", "HR");
  const isAdmin = hasRole("ADMIN");

  const [employees, setEmployees] = useState<Employee[]>([]);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [department, setDepartment] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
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

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError("");
    try {
      await api.createEmployee({
        name: name.trim(),
        employee_code: code.trim() || null,
        department: department.trim() || null,
      });
      setName("");
      setCode("");
      setDepartment("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create employee.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(emp: Employee) {
    if (!window.confirm(`Delete ${emp.name} and their face embeddings?`)) return;
    setError("");
    try {
      await api.deleteEmployee(emp.id);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete employee.");
    }
  }

  return (
    <section>
      <div className="page-header">
        <h1>Employees</h1>
      </div>

      <ErrorBanner message={error} />

      {canManage && (
        <form className="card form-grid" onSubmit={handleCreate}>
          <div>
            <label htmlFor="emp-name">Full name</label>
            <input
              id="emp-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Rahul Sharma"
              required
            />
          </div>
          <div>
            <label htmlFor="emp-code">Employee code</label>
            <input
              id="emp-code"
              type="text"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="Optional (e.g. EMP-001)"
            />
          </div>
          <div>
            <label htmlFor="emp-dept">Department</label>
            <input
              id="emp-dept"
              type="text"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="Optional"
            />
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={busy}>
              {busy ? "Saving..." : "Add employee"}
            </button>
          </div>
        </form>
      )}

      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Code</th>
            <th>Department</th>
            <th>Face samples</th>
            <th>Status</th>
            {isAdmin && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {employees.length === 0 ? (
            <tr>
              <td colSpan={isAdmin ? 6 : 5} className="empty">
                No employees added yet
              </td>
            </tr>
          ) : (
            employees.map((emp) => (
              <tr key={emp.id}>
                <td>{emp.name}</td>
                <td>{emp.employee_code ?? "-"}</td>
                <td>{emp.department ?? "-"}</td>
                <td>{emp.embedding_samples}</td>
                <td>{emp.is_active ? "Active" : "Inactive"}</td>
                {isAdmin && (
                  <td>
                    <button
                      type="button"
                      className="btn btn-danger"
                      onClick={() => handleDelete(emp)}
                    >
                      Delete
                    </button>
                  </td>
                )}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </section>
  );
}
