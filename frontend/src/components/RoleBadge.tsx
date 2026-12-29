import type { Role } from "../types";

export function RoleBadge({ role }: { role: Role }) {
  return <span className={`badge badge-${role.toLowerCase()}`}>{role}</span>;
}
