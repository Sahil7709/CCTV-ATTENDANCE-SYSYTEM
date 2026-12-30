import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "../components/Layout";
import { AttendancePage } from "../pages/AttendancePage";
import { AuditLogsPage } from "../pages/AuditLogsPage";
import { EmployeesPage } from "../pages/EmployeesPage";
import { EnrollPage } from "../pages/EnrollPage";
import { LeavesPage } from "../pages/LeavesPage";
import { LiveViewPage } from "../pages/LiveViewPage";
import { LoginPage } from "../pages/LoginPage";
import { UnauthorizedPage } from "../pages/UnauthorizedPage";
import { UsersPage } from "../pages/UsersPage";
import { ProtectedRoute } from "./ProtectedRoute";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />

      <Route element={<ProtectedRoute allowedRoles={["ADMIN", "HR", "VIEWER"]} />}>
        <Route element={<Layout />}>
          <Route index element={<Navigate to="/attendance" replace />} />
          <Route path="/attendance" element={<AttendancePage />} />
          <Route path="/employees" element={<EmployeesPage />} />
          <Route path="/leaves" element={<LeavesPage />} />

          <Route element={<ProtectedRoute allowedRoles={["ADMIN", "HR"]} />}>
            <Route path="/live" element={<LiveViewPage />} />
            <Route path="/enroll" element={<EnrollPage />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
            <Route path="/users" element={<UsersPage />} />
            <Route path="/audit" element={<AuditLogsPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/attendance" replace />} />
    </Routes>
  );
}
