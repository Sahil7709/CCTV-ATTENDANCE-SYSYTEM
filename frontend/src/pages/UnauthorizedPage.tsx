import { Link } from "react-router-dom";
import { RoleBadge } from "../components/RoleBadge";
import { useAuth } from "../context/useAuth";

export function UnauthorizedPage() {
  const { user } = useAuth();
  return (
    <div className="auth-form-pane" style={{ minHeight: "100dvh", alignItems: "center" }}>
      <div className="card auth-card" style={{ textAlign: "center" }}>
        <h1>Access Restricted</h1>
        <p className="hint" style={{ marginTop: 8, marginBottom: 16 }}>
          Your current role does not have permission to access this page.
        </p>
        {user && (
          <div style={{ marginBottom: 18 }}>
            <RoleBadge role={user.role} />
          </div>
        )}
        <Link className="btn btn-primary btn-full" to="/dashboard">
          Return to Dashboard
        </Link>
      </div>
    </div>
  );
}
