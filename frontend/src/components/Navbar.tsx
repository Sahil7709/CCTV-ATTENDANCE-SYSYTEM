import { NavLink } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import { RoleBadge } from "./RoleBadge";

export function Navbar() {
  const { user, logout, hasRole } = useAuth();

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <div className="nav-brand">CCTV Attendance</div>
        <nav className="nav-links">
          <NavLink to="/attendance" className={({ isActive }) => (isActive ? "active" : "")}>
            Attendance
          </NavLink>
          <NavLink to="/employees" className={({ isActive }) => (isActive ? "active" : "")}>
            Employees
          </NavLink>
          <NavLink to="/leaves" className={({ isActive }) => (isActive ? "active" : "")}>
            Leaves
          </NavLink>
          {hasRole("ADMIN", "HR") && (
            <>
              <NavLink to="/live" className={({ isActive }) => (isActive ? "active" : "")}>
                Live View
              </NavLink>
              <NavLink to="/enroll" className={({ isActive }) => (isActive ? "active" : "")}>
                Enroll
              </NavLink>
            </>
          )}
          {hasRole("ADMIN") && (
            <>
              <NavLink to="/users" className={({ isActive }) => (isActive ? "active" : "")}>
                Users
              </NavLink>
              <NavLink to="/audit" className={({ isActive }) => (isActive ? "active" : "")}>
                Audit Logs
              </NavLink>
            </>
          )}
        </nav>
        {user && (
          <div className="nav-user">
            <span className="nav-user-name">{user.full_name}</span>
            <RoleBadge role={user.role} />
            <button type="button" className="btn btn-secondary" onClick={logout}>
              Sign out
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
