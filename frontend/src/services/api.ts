import type {
  AttendanceEvent,
  AttendanceRecord,
  AuditLogEntry,
  CameraInfo,
  CreateEmployeePayload,
  CreateLeavePayload,
  CreateUserPayload,
  Employee,
  EnrollResponse,
  LeaveRecord,
  LeaveStatus,
  Role,
  TokenResponse,
  UpdateEmployeePayload,
  User,
} from "../types";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");
const API_PREFIX = `${BASE_URL}/api/v1`;

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

let getToken: () => string | null = () => null;
let onUnauthorized: () => void = () => {};

export function configureApiAuth(
  tokenGetter: () => string | null,
  unauthorizedHandler: () => void,
): void {
  getToken = tokenGetter;
  onUnauthorized = unauthorizedHandler;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_PREFIX}${path}`, { ...init, headers });

  if (res.status === 401 && path !== "/auth/login") {
    onUnauthorized();
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      }
    } catch {
      // Keep fallback message when body is not JSON.
    }
    throw new ApiError(res.status, message);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export const api = {
  login(email: string, password: string): Promise<TokenResponse> {
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  me(): Promise<User> {
    return request<User>("/auth/me");
  },
  getAttendance(date: string, signal?: AbortSignal): Promise<AttendanceRecord[]> {
    return request<AttendanceRecord[]>(`/attendance?date=${encodeURIComponent(date)}`, { signal });
  },
  getAttendanceEvents(
    employeeId: string,
    date: string,
    signal?: AbortSignal,
  ): Promise<AttendanceEvent[]> {
    return request<AttendanceEvent[]>(
      `/attendance/events/${encodeURIComponent(employeeId)}?date=${encodeURIComponent(date)}`,
      { signal },
    );
  },
  getLeaves(date?: string, signal?: AbortSignal): Promise<LeaveRecord[]> {
    const query = date ? `?date=${encodeURIComponent(date)}` : "";
    return request<LeaveRecord[]>(`/leaves${query}`, { signal });
  },
  createLeave(payload: CreateLeavePayload): Promise<LeaveRecord> {
    return request<LeaveRecord>("/leaves", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateLeaveStatus(leaveId: string, status: LeaveStatus): Promise<LeaveRecord> {
    return request<LeaveRecord>(`/leaves/${encodeURIComponent(leaveId)}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
  },
  deleteLeave(leaveId: string): Promise<void> {
    return request<void>(`/leaves/${encodeURIComponent(leaveId)}`, {
      method: "DELETE",
    });
  },
  async exportAttendanceCsv(date: string): Promise<Blob> {
    const headers = new Headers();
    const token = getToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    const res = await fetch(`${API_PREFIX}/attendance/export?date=${encodeURIComponent(date)}`, {
      headers,
      cache: "no-store",
    });
    if (res.status === 401) {
      onUnauthorized();
    }
    if (!res.ok) {
      throw new ApiError(res.status, `Export failed (${res.status})`);
    }
    return res.blob();
  },
  getEmployees(signal?: AbortSignal): Promise<Employee[]> {
    return request<Employee[]>("/employees", { signal });
  },
  createEmployee(payload: CreateEmployeePayload): Promise<Employee> {
    return request<Employee>("/employees", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateEmployee(employeeId: string, payload: UpdateEmployeePayload): Promise<Employee> {
    return request<Employee>(`/employees/${encodeURIComponent(employeeId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  deleteEmployee(employeeId: string): Promise<void> {
    return request<void>(`/employees/${encodeURIComponent(employeeId)}`, {
      method: "DELETE",
    });
  },
  deleteEmployeeEmbeddings(employeeId: string): Promise<void> {
    return request<void>(`/employees/${encodeURIComponent(employeeId)}/embeddings`, {
      method: "DELETE",
    });
  },
  enrollEmployee(employeeId: string, files: File[]): Promise<EnrollResponse> {
    const body = new FormData();
    files.forEach((f) => body.append("files", f));
    return request<EnrollResponse>(`/employees/${encodeURIComponent(employeeId)}/enroll`, {
      method: "POST",
      body,
    });
  },
  getUsers(signal?: AbortSignal): Promise<User[]> {
    return request<User[]>("/users", { signal });
  },
  createUser(payload: CreateUserPayload): Promise<User> {
    return request<User>("/users", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  updateUserRole(userId: string, role: Role, is_active?: boolean): Promise<User> {
    return request<User>(`/users/${encodeURIComponent(userId)}`, {
      method: "PATCH",
      body: JSON.stringify({ role, is_active }),
    });
  },
  getAuditLogs(action = "", limit = 100, signal?: AbortSignal): Promise<AuditLogEntry[]> {
    const params = new URLSearchParams({ limit: String(limit) });
    if (action.trim()) params.set("action", action.trim());
    return request<AuditLogEntry[]>(`/audit?${params.toString()}`, { signal });
  },
  getCameras(signal?: AbortSignal): Promise<CameraInfo[]> {
    return request<CameraInfo[]>("/cameras", { signal });
  },
  async getCameraSnapshot(
    cameraId: number,
    overlay: boolean,
    signal?: AbortSignal,
  ): Promise<Blob> {
    const headers = new Headers();
    const token = getToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    const res = await fetch(
      `${API_PREFIX}/cameras/${cameraId}/snapshot?overlay=${overlay ? "true" : "false"}`,
      { headers, signal, cache: "no-store" },
    );
    if (res.status === 401) {
      onUnauthorized();
    }
    if (!res.ok) {
      let message = `Camera unavailable (${res.status})`;
      try {
        const errBody = await res.json();
        if (typeof errBody?.detail === "string") {
          message = errBody.detail;
        }
      } catch {
        // Keep fallback message when body is not JSON.
      }
      throw new ApiError(res.status, message);
    }
    return res.blob();
  },
};
