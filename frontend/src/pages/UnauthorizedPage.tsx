import { Link } from "react-router-dom";

export function UnauthorizedPage() {
  return (
    <div className="page">
      <div className="card">
        <h1>Access Denied</h1>
        <p className="hint">Your role does not have permission to view this page.</p>
        <Link className="btn btn-primary" to="/attendance">
          Back to Attendance
        </Link>
      </div>
    </div>
  );
}
