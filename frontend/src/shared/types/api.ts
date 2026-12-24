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

export interface ResumeUploadAcceptedDTO {
  resume_id: string;
  version_id: string;
  job_id: string | null;
  status: string;
  message: string;
}

export interface ExtractedSkillDTO {
  skill_id: string;
  skill_name: string;
  slug: string;
  category: string;
  confidence_score: number;
  proficiency_estimate: number | null;
  extraction_source: string;
  evidence: string | null;
}

export interface ResumeProfileDetailDTO {
  resume_id: string;
  processing_status: string;
  summary: string | null;
  education: Array<Record<string, unknown>>;
  experience: Array<Record<string, unknown>>;
  projects: Array<Record<string, unknown>>;
  certifications: Array<Record<string, unknown>>;
  contact_metadata: Record<string, unknown>;
  extracted_entities: Record<string, unknown>;
  skills: ExtractedSkillDTO[];
  embeddings_stored: number;
}

export interface AuditSuggestionDTO {
  id: string;
  analysis_id: string;
  section_name: string;
  original_text: string;
  issue_category: string;
  severity: "critical" | "warning" | "info";
  explanation: string;
  recommended_improvement: string;
  suggested_rewrite: string;
  confidence_score: number;
  decision_status: "pending" | "accepted" | "rejected" | "edited" | "regenerate_requested";
  user_edited_text: string | null;
  user_feedback: string | null;
  rewrite_version: number;
  reviewed_at: string | null;
  created_at: string;
}

export interface ResumeEvaluationDTO {
  id: string | null;
  resume_id: string;
  resume_version_id: string | null;
  overall_score: number | null;
  ats_score: number | null;
  clarity_score: number | null;
  impact_score: number | null;
  formatting_score: number | null;
  strengths: string[];
  weaknesses: string[];
  improvement_suggestions: Array<Record<string, unknown>>;
  diagnostics: Array<Record<string, unknown>>;
  score_breakdown: Record<string, unknown>;
  score_limitations: string[];
  model_metadata: Record<string, unknown>;
  audit_suggestions: AuditSuggestionDTO[];
  created_at: string | null;
}

export interface CareerRoleDTO {
  id: string;
  slug: string;
  title: string;
  description: string;
  career_category: string;
  seniority_level: string;
  typical_responsibilities: string[];
}

export interface CareerRoleDetailDTO extends CareerRoleDTO {
  required_skills: Array<{
    skill_id: string;
    skill_slug: string;
    skill_name: string;
    category: string;
    importance_level: string;
    weight: number;
    target_proficiency: number;
  }>;
}

export interface CareerRecommendationItemDTO {
  career_role_id: string | null;
  career_slug: string;
  career_title: string;
  career_category: string;
  onet_code: string | null;
  esco_uri: string | null;
  match_percentage: number;
  matching_skills: string[];
  missing_skills: string[];
  relevant_projects: string[];
  why_this_career_suits_you: string;
  possible_challenges: string[];
  recommended_next_steps: string[];
  score_breakdown: Record<string, number>;
}

export interface CareerRecommendationSavedDTO {
  id: string;
  resume_id: string | null;
  career_role_id: string;
  match_score: number;
  semantic_similarity_score: number | null;
  skill_overlap_score: number | null;
  explanation: string | null;
  score_breakdown: Record<string, unknown>;
}

export interface SkillGapReportDTO {
  id: string;
  resume_id: string | null;
  career_role_id: string;
  readiness_score: number;
  existing_skills: Array<Record<string, unknown>>;
  weak_skills: Array<Record<string, unknown>>;
  missing_skills: Array<Record<string, unknown>>;
  gap_summary: Record<string, unknown>;
}

export interface LearningMilestoneDTO {
  id: string;
  sequence_order: number;
  title: string;
  description: string;
  target_skills: string[];
  estimated_hours: number | null;
}

export interface LearningPlanProgressSummaryDTO {
  completed_milestones: number;
  pending_milestones: number;
  total_milestones: number;
  progress_percentage: number;
  skill_completion_status: Record<string, string>;
  milestone_statuses?: Record<string, string>;
}

export interface LearningPlanDTO {
  id: string;
  career_role_id: string;
  skill_gap_analysis_id: string | null;
  title: string;
  roadmap: {
    summary?: string;
    knowledge_level?: string;
    learning_preference?: string;
    skipped_mastered_skills?: string[];
    phases?: Array<{
      phase_number: number;
      title: string;
      why_phase_included: string;
      skills_covered: string[];
      portfolio_project: string;
      expected_outcomes: string[];
      milestones: Array<{
        week_number: number;
        title: string;
        skills_to_acquire: string[];
        recommended_resources: Array<{
          title: string;
          provider: string;
          url: string;
          resource_type: string;
          estimated_hours: number;
        }>;
        practical_assignments: string[];
        assessment_checkpoint: string;
        estimated_hours: number;
      }>;
    }>;
  };
  estimated_total_weeks: number | null;
  hours_per_week: number;
  created_at: string;
  milestones: LearningMilestoneDTO[];
  progress_summary: LearningPlanProgressSummaryDTO | null;
}

export interface ConversationSessionDTO {
  id: string;
  resume_id: string | null;
  career_role_id: string | null;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationMessageDTO {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  metadata_json: {
    agents_invoked?: string[];
    tools_used?: string[];
    requires_approval?: boolean;
    pending_action?: string | null;
    evidence_citations?: string[];
    structured_data?: Record<string, unknown>;
  };
  created_at: string;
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
