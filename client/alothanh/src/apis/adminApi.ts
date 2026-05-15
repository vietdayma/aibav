import {
  User,
  UserListResponse,
  CreateUserPayload,
  UpdateUserPayload,
  UserFilters,
} from "../types/user";

const BASE_URL = (process.env.REACT_APP_API_URL || "http://localhost:8000") + "/api/v1";
const ADMIN_BASE = `${BASE_URL}/admin`;

async function apiFetch<T>(url: string, options?: RequestInit): Promise<T> {
  const token = localStorage.getItem("auth_token");
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    ...options,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const errorDetail = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
    throw new Error(errorDetail || `HTTP ${res.status}`);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

// ── Overview types ────────────────────────────────────────────────────────────
export interface OverviewStats {
  users: { total: number; active: number; students: number; admins: number };
  conversations: { total: number; messages_total: number; messages_today: number };
  agent_distribution: { agent_code: string; name: string; conversations: number; percentage: number }[];
  weekly_trend: { date: string; messages: number }[];
}
export interface ServiceHealth {
  services: { name: string; status: string; latency_ms: number | null }[];
  checked_at: string;
}
export interface PipelineHealth {
  chromadb: Record<string, number>;
  minio: string;
  postgres: string;
}

// ── Events types ──────────────────────────────────────────────────────────────
export interface EventItem {
  id: string; event_id: string; title: string; date: string | null;
  location: string | null; capacity: number; registered: number;
  status: "upcoming" | "ongoing" | "ended"; category: string;
  credit_points: number; description: string | null; banner_url: string | null;
  is_active: boolean; created_at: string | null;
}
export interface EventListResponse { items: EventItem[]; total: number; page: number; page_size: number; }
export interface CreateEventPayload {
  title: string; date?: string; location?: string; capacity?: number;
  category?: string; credit_points?: number; description?: string;
}

// ── Scholarship types ─────────────────────────────────────────────────────────
export interface ScholarshipItem {
  id: string; title: string; provider: string; amount: string | null;
  description: string | null; deadline: string | null; gpa_required: number;
  category: "internal" | "external"; status: "open" | "closed" | "draft";
  applicants: number; banner_url: string | null; is_active: boolean;
}
export interface ScholarshipListResponse { items: ScholarshipItem[]; total: number; page: number; page_size: number; }
export interface CreateScholarshipPayload {
  title: string; provider: string; amount?: string; description?: string;
  deadline?: string; gpa_required?: number; category?: string;
}

// ── Agent Monitor types ───────────────────────────────────────────────────────
export interface AgentStat {
  id: string; agent_code: string; name: string; status: string; model: string;
  calls: number; success: number; errors: number; avg_latency: number;
  tokens_today: number; tokens_total: number; cost_today: number; cost_total: number;
  messages_today: number;
  chart_data: { date: string; calls: number; tokens: number; cost: number; latency: number }[];
  pricing: { model: string; input_per_1m: number; output_per_1m: number; currency: string };
}
export interface AgentLog {
  time: string; level: "info" | "warn" | "error"; agent: string;
  agent_code: string; message: string; latency_ms: number | null; tokens: number | null; cost_usd?: number;
}

// ═══════════════════════════════════════════════════════════════════════════════
const adminApi = {
  // ─── Users ───────────────────────────────────────────────────────────────────
  getUsers: (filters: Partial<UserFilters>): Promise<UserListResponse> => {
    const params = new URLSearchParams();
    if (filters.page)      params.set("page", String(filters.page));
    if (filters.page_size) params.set("page_size", String(filters.page_size));
    if (filters.search)    params.set("search", filters.search);
    if (filters.role && filters.role !== "all") params.set("role", filters.role);
    if (filters.is_active !== null && filters.is_active !== undefined)
      params.set("is_active", String(filters.is_active));
    if (filters.major_code) params.set("major_code", filters.major_code);
    return apiFetch<UserListResponse>(`${ADMIN_BASE}/users?${params.toString()}`);
  },

  getUserById: (id: string): Promise<User> =>
    apiFetch<User>(`${ADMIN_BASE}/users/${id}`),

  createUser: (data: CreateUserPayload): Promise<User> =>
    apiFetch<User>(`${ADMIN_BASE}/users`, { method: "POST", body: JSON.stringify(data) }),

  updateUser: (id: string, data: UpdateUserPayload): Promise<User> =>
    apiFetch<User>(`${ADMIN_BASE}/users/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  deleteUser: (id: string, hard = false): Promise<void> =>
    apiFetch<void>(`${ADMIN_BASE}/users/${id}?hard=${hard}`, { method: "DELETE" }),

  toggleUserStatus: (id: string): Promise<{ id: string; is_active: boolean }> =>
    apiFetch(`${ADMIN_BASE}/users/${id}/toggle-status`, { method: "POST" }),

  // ─── Overview ────────────────────────────────────────────────────────────────
  getOverview: (): Promise<OverviewStats> =>
    apiFetch<OverviewStats>(`${ADMIN_BASE}/overview`),

  getServiceHealth: (): Promise<ServiceHealth> =>
    apiFetch<ServiceHealth>(`${BASE_URL}/system/service-health`),

  getPipelineHealth: (): Promise<PipelineHealth> =>
    apiFetch<PipelineHealth>(`${BASE_URL}/system/pipeline-health`),

  // ─── Events ──────────────────────────────────────────────────────────────────
  getEvents: (params?: { search?: string; status?: string; page?: number; page_size?: number }): Promise<EventListResponse> => {
    const p = new URLSearchParams();
    if (params?.search)    p.set("search", params.search);
    if (params?.status)    p.set("status", params.status);
    if (params?.page)      p.set("page", String(params.page));
    if (params?.page_size) p.set("page_size", String(params.page_size));
    return apiFetch<EventListResponse>(`${ADMIN_BASE}/events?${p.toString()}`);
  },

  createEvent: (data: CreateEventPayload): Promise<EventItem> =>
    apiFetch<EventItem>(`${ADMIN_BASE}/events`, { method: "POST", body: JSON.stringify(data) }),

  updateEvent: (eventId: string, data: Partial<CreateEventPayload>): Promise<EventItem> =>
    apiFetch<EventItem>(`${ADMIN_BASE}/events/${eventId}`, { method: "PATCH", body: JSON.stringify(data) }),

  deleteEvent: (eventId: string): Promise<void> =>
    apiFetch<void>(`${ADMIN_BASE}/events/${eventId}`, { method: "DELETE" }),

  // ─── Scholarships ─────────────────────────────────────────────────────────────
  getScholarships: (params?: { search?: string; status?: string; category?: string; page?: number }): Promise<ScholarshipListResponse> => {
    const p = new URLSearchParams();
    if (params?.search)   p.set("search", params.search);
    if (params?.status)   p.set("status", params.status);
    if (params?.category) p.set("category", params.category);
    if (params?.page)     p.set("page", String(params.page));
    return apiFetch<ScholarshipListResponse>(`${ADMIN_BASE}/scholarships?${p.toString()}`);
  },

  createScholarship: (data: CreateScholarshipPayload): Promise<ScholarshipItem> =>
    apiFetch<ScholarshipItem>(`${ADMIN_BASE}/scholarships`, { method: "POST", body: JSON.stringify(data) }),

  updateScholarship: (id: string, data: Partial<CreateScholarshipPayload>): Promise<ScholarshipItem> =>
    apiFetch<ScholarshipItem>(`${ADMIN_BASE}/scholarships/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  deleteScholarship: (id: string): Promise<void> =>
    apiFetch<void>(`${ADMIN_BASE}/scholarships/${id}`, { method: "DELETE" }),

  // ─── Agent Monitor ────────────────────────────────────────────────────────────
  getAgentStats: (): Promise<{ agents: AgentStat[]; generated_at: string }> =>
    apiFetch(`${ADMIN_BASE}/agents/stats`),

  getAgentLogs: (agentCode?: string, limit = 50): Promise<{ logs: AgentLog[]; count: number }> => {
    const p = new URLSearchParams({ limit: String(limit) });
    if (agentCode) p.set("agent_code", agentCode);
    return apiFetch(`${ADMIN_BASE}/agents/logs?${p.toString()}`);
  },

  // ─── Settings ────────────────────────────────────────────────────────────────
  getSettings: (): Promise<Record<string, any>> =>
    apiFetch(`${ADMIN_BASE}/settings`),

  updateSettings: (data: Record<string, any>): Promise<any> =>
    apiFetch(`${ADMIN_BASE}/settings`, { method: "PUT", body: JSON.stringify(data) }),

  // ─── Agent Interactions (Registration/Applications) ──────────────────────────
  registerEvent: (data: any): Promise<any> =>
    apiFetch(`${BASE_URL}/agents/event/register`, { method: "POST", body: JSON.stringify(data) }),

  applyScholarship: (data: any): Promise<any> =>
    apiFetch(`${BASE_URL}/agents/scholarship/apply`, { method: "POST", body: JSON.stringify(data) }),

  getEventRegistrations: (): Promise<any[]> =>
    apiFetch<any[]>(`${BASE_URL}/agents/event/admin/registrations`),

  getScholarshipApplications: (): Promise<any[]> =>
    apiFetch<any[]>(`${BASE_URL}/agents/scholarship/admin/applications`),
};

export default adminApi;
