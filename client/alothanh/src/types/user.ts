// User domain types — matching server/models/users.py

export type UserRole = "student" | "admin" | "staff";

export interface User {
  id: string;
  student_id: string | null;
  email: string;
  full_name: string;
  phone: string | null;
  role: UserRole;
  major_code: string | null;
  year: number | null;
  faculty: string | null;
  avatar_url: string | null;
  is_active: boolean;
  email_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login_at: string | null;
}

export interface UserListResponse {
  items: User[];
  total: number;
  page: number;
  page_size: number;
}

export interface CreateUserPayload {
  student_id?: string;
  email: string;
  full_name: string;
  phone?: string;
  role: UserRole;
  major_code?: string;
  year?: number;
  faculty?: string;
  password: string;
}

export interface UpdateUserPayload {
  student_id?: string;
  email?: string;
  full_name?: string;
  phone?: string;
  role?: UserRole;
  major_code?: string;
  year?: number;
  faculty?: string;
  is_active?: boolean;
}

export interface UserFilters {
  search: string;
  role: UserRole | "all";
  is_active: boolean | null;
  major_code: string;
  page: number;
  page_size: number;
}
