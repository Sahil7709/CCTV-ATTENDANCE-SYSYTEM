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
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editCode, setEditCode] = useState("");
  const [editDepartment, setEditDepartment] = useState("");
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

  function startEdit(emp: Employee) {
    setEditingId(emp.id);
    setEditName(emp.name);
    setEditCode(emp.employee_code ?? "");
    setEditDepartment(emp.department ?? "");
  }

  async function handleSaveEdit(employeeId: string) {
    if (!editName.trim()) {
      setError("Employee name cannot be empty.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api.updateEmployee(employeeId, {
        name: editName.trim(),
        employee_code: editCode.trim() || null,
        department: editDepartment.trim() || null,
      });
      setEditingId(null);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update employee.");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleActive(emp: Employee) {
    setError("");
    try {
      await api.updateEmployee(emp.id, { is_active: !emp.is_active });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update employee status.");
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
            {canManage && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {employees.length === 0 ? (
            <tr>
              <td colSpan={canManage ? 6 : 5} className="empty">
                No employees added yet
              </td>
            </tr>
          ) : (
            employees.map((emp) => {
              const isEditing = editingId === emp.id;
              return (
                <tr key={emp.id}>
                  <td>
                    {isEditing ? (
                      <input
                        type="text"
                        aria-label="Edit name"
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                      />
                    ) : (
                      emp.name
                    )}
                  </td>
                  <td>
                    {isEditing ? (
                      <input
                        type="text"
                        aria-label="Edit employee code"
                        value={editCode}
                        onChange={(e) => setEditCode(e.target.value)}
                      />
                    ) : (
                      (emp.employee_code ?? "-")
                    )}
                  </td>
                  <td>
                    {isEditing ? (
                      <input
                        type="text"
                        aria-label="Edit department"
                        value={editDepartment}
                        onChange={(e) => setEditDepartment(e.target.value)}
                      />
                    ) : (
                      (emp.department ?? "-")
                    )}
                  </td>
                  <td>{emp.embedding_samples}</td>
                  <td>
                    <span className={`badge ${emp.is_active ? "badge-on-time" : "badge-viewer"}`}>
                      {emp.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  {canManage && (
                    <td>
                      <div className="row-actions">
                        {isEditing ? (
                          <>
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={busy}
                              onClick={() => handleSaveEdit(emp.id)}
                            >
                              Save
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => setEditingId(null)}
                            >
                              Cancel
                            </button>
                          </>
                        ) : (
                          <>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => startEdit(emp)}
                            >
                              Edit
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => handleToggleActive(emp)}
                            >
                              {emp.is_active ? "Deactivate" : "Activate"}
                            </button>
                            {isAdmin && (
                              <button
                                type="button"
                                className="btn btn-danger btn-sm"
                                onClick={() => handleDelete(emp)}
                              >
                                Delete
                              </button>
                            )}
                          </>
                        )}
                      </div>
                    </td>
                  )}
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </section>
  );
}
