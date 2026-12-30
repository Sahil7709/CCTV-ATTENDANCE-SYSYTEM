import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../context/useAuth";

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

function initials(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function Sidebar({ open, onClose }: SidebarProps) {
  const { user, hasRole, logout } = useAuth();

  return (
    <aside className={`sidebar ${open ? "open" : ""}`} aria-label="Sidebar navigation">
      <div className="sidebar-brand">
        <Link to="/dashboard" className="sidebar-brand" style={{ border: 0, padding: 0 }} onClick={onClose}>
          <span className="brand-mark" aria-hidden="true">CA</span>
          <span>CCTV Attendance</span>
        </Link>
        <button
          type="button"
          className="sidebar-close"
          aria-label="Close navigation menu"
          onClick={onClose}
        >
          &times;
        </button>
      </div>

      <nav className="sidebar-nav" aria-label="Primary">
        <div>
          <div className="nav-group-label">Workspace</div>
          <div className="nav-group">
            <NavLink to="/dashboard" className="nav-item" onClick={onClose}>
              Dashboard
            </NavLink>
            <NavLink to="/attendance" className="nav-item" onClick={onClose}>
              Attendance
            </NavLink>
            <NavLink to="/employees" className="nav-item" onClick={onClose}>
              Employees
            </NavLink>
            <NavLink to="/leaves" className="nav-item" onClick={onClose}>
              Leaves &amp; Permissions
            </NavLink>
          </div>
        </div>

        {hasRole("ADMIN", "HR") && (
          <div>
            <div className="nav-group-label">HR &amp; Cameras</div>
            <div className="nav-group">
              <NavLink to="/live" className="nav-item" onClick={onClose}>
                Live View
              </NavLink>
              <NavLink to="/enroll" className="nav-item" onClick={onClose}>
                Enroll Faces
              </NavLink>
            </div>
          </div>
        )}

        {hasRole("ADMIN") && (
          <div>
            <div className="nav-group-label">Administration</div>
            <div className="nav-group">
              <NavLink to="/users" className="nav-item" onClick={onClose}>
                Users &amp; Roles
              </NavLink>
              <NavLink to="/audit" className="nav-item" onClick={onClose}>
                Audit Logs
              </NavLink>
            </div>
          </div>
        )}
      </nav>

      {user && (
        <div className="sidebar-footer">
          <span className="avatar" aria-hidden="true">
            {initials(user.full_name)}
          </span>
          <div className="sidebar-user-meta">
            <div className="sidebar-user-name">{user.full_name}</div>
            <div className="sidebar-user-email">{user.email}</div>
          </div>
          <button type="button" className="btn btn-ghost-dark btn-sm" onClick={logout}>
            Exit
          </button>
        </div>
      )}
    </aside>
  );
}
