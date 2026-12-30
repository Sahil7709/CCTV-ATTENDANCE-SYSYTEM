import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { ErrorBanner } from "../components/ErrorBanner";
import { RoleBadge } from "../components/RoleBadge";
import { useAuth } from "../context/useAuth";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email.trim(), password);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-shell">
      <aside className="auth-hero">
        <div className="auth-hero-brand">
          <span className="brand-mark" aria-hidden="true">CA</span>
          <span>CCTV Attendance</span>
        </div>

        <div>
          <h1>Automatic, role-secured attendance for your office.</h1>
          <p>
            Track staff check-ins, lunch and tea break remarks, leaves, and approved exceptions
            automatically while keeping camera feeds and biometric data strictly protected.
          </p>
          <div className="auth-features">
            <div className="auth-feature">
              <span className="auth-feature-dot" aria-hidden="true" />
              <span>Shift policy: 10:00 AM–7:00 PM · Lunch 1:00–1:45 PM · Tea 4:00–4:15 PM</span>
            </div>
            <div className="auth-feature">
              <span className="auth-feature-dot" aria-hidden="true" />
              <span>Unknown enquiry visitors are automatically excluded from attendance</span>
            </div>
            <div className="auth-feature">
              <span className="auth-feature-dot" aria-hidden="true" />
              <span>Role-based workflows for Admin, HR, and Viewers with full audit trail</span>
            </div>
          </div>
        </div>

        <p style={{ fontSize: 12, color: "#93c5fd" }}>
          Protected by JWT authentication, bcrypt hashing, and least-privilege RBAC.
        </p>
      </aside>

      <main className="auth-form-pane">
        <form className="card auth-card" onSubmit={handleSubmit}>
          <h1>Sign in</h1>
          <p className="hint" style={{ marginTop: 6, marginBottom: 18 }}>
            Enter your company account credentials to continue.
          </p>

          <ErrorBanner message={error} />

          <div className="field">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="username"
              spellCheck={false}
              enterKeyHint="next"
              placeholder="name@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="field">
            <label htmlFor="password">Password</label>
            <div className="password-field">
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                enterKeyHint="done"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button
                type="button"
                className="password-toggle"
                aria-label={showPassword ? "Hide password" : "Show password"}
                onClick={() => setShowPassword((s) => !s)}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </div>

          <button className="btn btn-primary btn-full" type="submit" disabled={busy}>
            {busy ? "Signing in..." : "Sign in"}
          </button>

          <div className="role-guide" aria-label="Role access overview">
            <div className="role-guide-row">
              <RoleBadge role="ADMIN" />
              <span>Full system, users, audit logs &amp; deletions</span>
            </div>
            <div className="role-guide-row">
              <RoleBadge role="HR" />
              <span>Employees, face enrollment, leaves, live view &amp; CSV</span>
            </div>
            <div className="role-guide-row">
              <RoleBadge role="VIEWER" />
              <span>Read-only attendance, directory &amp; leave view</span>
            </div>
          </div>
        </form>
      </main>
    </div>
  );
}
