import { useAuth } from "../context/useAuth";
import { RoleBadge } from "./RoleBadge";

interface TopbarProps {
  title: string;
  onOpenMenu: () => void;
}

export function Topbar({ title, onOpenMenu }: TopbarProps) {
  const { user, logout } = useAuth();

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="menu-toggle"
          aria-label="Open navigation menu"
          onClick={onOpenMenu}
        >
          &#9776;
        </button>
        <span className="topbar-title">{title}</span>
      </div>
      {user && (
        <div className="topbar-right">
          <span className="muted hide-xs">{user.full_name}</span>
          <RoleBadge role={user.role} />
          <button type="button" className="btn btn-secondary btn-sm" onClick={logout}>
            Sign out
          </button>
        </div>
      )}
    </header>
  );
}
