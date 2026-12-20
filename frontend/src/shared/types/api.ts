export type UserRole = "user" | "admin";

export interface UserDTO {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface TokenPairResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_at: string;
  user: UserDTO;
}

export interface ResumeVersionDTO {
  id: string;
  resume_id: string;
  version_number: number;
  original_filename: string;
  file_format: "pdf" | "docx" | "txt";
  file_size_bytes: number;
  processing_status: string;
  language_code: string | null;
  page_count: number | null;
  change_summary: string | null;
  error_message: string | null;
  uploaded_at: string;
}

export interface ResumeDTO {
  id: string;
  user_id: string;
  title: string;
  target_role_hint: string | null;
  original_filename: string;
  file_format: "pdf" | "docx" | "txt";
  file_size_bytes: number;
  processing_status: string;
  current_version_number: number;
  uploaded_at: string;
  updated_at: string;
  versions: ResumeVersionDTO[];
}

export interface HealthReadyDTO {
  status: "ready" | "degraded";
  checks: Record<string, string>;
  llm_configured: boolean;
}

export interface ApiErrorPayload {
  error?: {
    code?: string;
    message?: string;
    details?: Record<string, unknown>;
    request_id?: string | null;
  };
}
