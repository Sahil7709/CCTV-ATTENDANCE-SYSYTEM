import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";

const PAGE_TITLES: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/attendance": "Office Attendance",
  "/employees": "Employees",
  "/leaves": "Leaves & Permissions",
  "/live": "Live View",
  "/enroll": "Enroll Faces",
  "/users": "Users & Roles",
  "/audit": "Audit Logs",
};

export function Layout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const title = PAGE_TITLES[location.pathname] ?? "CCTV Attendance";

  useEffect(() => {
    if (!menuOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMenuOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [menuOpen]);

  return (
    <div className="app-shell">
      <div
        className={`drawer-backdrop ${menuOpen ? "open" : ""}`}
        aria-hidden="true"
        onClick={() => setMenuOpen(false)}
      />
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} />
      <div className="main-column">
        <Topbar title={title} onOpenMenu={() => setMenuOpen(true)} />
        <main className="page">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
