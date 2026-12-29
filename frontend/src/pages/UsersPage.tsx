import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { RoleBadge } from "../components/RoleBadge";
import { useAuth } from "../context/useAuth";
import { api } from "../services/api";
import type { Role, User } from "../types";

const ROLES: Role[] = ["ADMIN", "HR", "VIEWER"];

export function UsersPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>("VIEWER");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const data = await api.getUsers();
      if (!Array.isArray(data)) throw new Error("Unexpected response from API.");
      setUsers(data);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load users.");
    }
  }, []);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    api
      .getUsers(controller.signal)
      .then((data) => {
        if (!active) return;
        if (!Array.isArray(data)) throw new Error("Unexpected response from API.");
        setUsers(data);
        setError("");
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load users.");
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, []);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.createUser({
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        role,
      });
      setEmail("");
      setFullName("");
      setPassword("");
      setRole("VIEWER");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create user.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRoleChange(userId: string, nextRole: Role) {
    setError("");
    try {
      await api.updateUserRole(userId, nextRole);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update role.");
    }
  }

  return (
    <section>
      <div className="page-header">
        <h1>Users &amp; Roles (RBAC)</h1>
      </div>

      <ErrorBanner message={error} />

      <form className="card form-grid" onSubmit={handleCreate}>
        <div>
          <label htmlFor="u-name">Full name</label>
          <input
            id="u-name"
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
          />
        </div>
        <div>
          <label htmlFor="u-email">Email</label>
          <input
            id="u-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>
        <div>
          <label htmlFor="u-pass">Password (min 8 chars)</label>
          <input
            id="u-pass"
            type="password"
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>
        <div>
          <label htmlFor="u-role">Role</label>
          <select id="u-role" value={role} onChange={(e) => setRole(e.target.value as Role)}>
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>
        <div className="form-actions">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? "Creating..." : "Create user"}
          </button>
        </div>
      </form>

      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Current role</th>
            <th>Change role</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => {
            const isSelf = currentUser?.id === u.id;
            return (
              <tr key={u.id}>
                <td>{u.full_name}</td>
                <td>{u.email}</td>
                <td>
                  <RoleBadge role={u.role} />
                </td>
                <td>
                  <select
                    aria-label={`Role for ${u.email}`}
                    value={u.role}
                    disabled={isSelf}
                    onChange={(e) => handleRoleChange(u.id, e.target.value as Role)}
                  >
                    {ROLES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </td>
                <td>{u.is_active ? "Active" : "Inactive"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
