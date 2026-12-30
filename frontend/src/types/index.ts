export type Role = "ADMIN" | "HR" | "VIEWER";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Employee {
  id: string;
  employee_code: string | null;
  name: string;
  department: string | null;
  is_active: boolean;
  embedding_samples: number;
  created_at: string;
}

export interface AttendanceRecord {
  id: number;
  employee_id: string;
  employee_code: string | null;
  name: string;
  department: string | null;
  date: string;
  in_time: string;
  last_seen: string;
  duration_minutes: number;
  status: string;
}

export interface EnrollFileResult {
  file: string;
  status: string;
}

export interface EnrollResponse {
  employee_id: string;
  name: string;
  saved: number;
  total_samples: number;
  results: EnrollFileResult[];
}

export interface CreateEmployeePayload {
  name: string;
  employee_code?: string | null;
  department?: string | null;
}

export interface UpdateEmployeePayload {
  name?: string;
  employee_code?: string | null;
  department?: string | null;
  is_active?: boolean;
}

export interface AuditLogEntry {
  id: number;
  actor_user_id: string | null;
  actor_email: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: string | null;
  created_at: string;
}

export interface CreateUserPayload {
  email: string;
  full_name: string;
  password: string;
  role: Role;
}

export interface CameraInfo {
  id: number;
  name: string;
  source_type: string;
  active: boolean;
  connected: boolean;
}
