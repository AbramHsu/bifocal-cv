export type SessionStatus =
  | "created"
  | "resume_ready"
  | "jd_ready"
  | "context_ready"
  | "analyzed"
  | "supplemented"
  | "rewritten"
  | "checked"
  | "prepped";

export interface SessionSummary {
  id: string;
  title: string;
  status: SessionStatus;
  input_revision: number;
  created_at: string;
  updated_at: string;
}

export interface Basics {
  name: string;
  headline: string;
  email: string;
  phone: string;
  city: string;
  links: string[];
}

export interface SkillGroup {
  category: string;
  items: string[];
}

export interface Experience {
  company: string;
  title: string;
  start: string;
  end: string;
  location: string;
  bullets: string[];
}

export interface Project {
  name: string;
  role: string;
  start: string;
  end: string;
  bullets: string[];
  tech: string[];
}

export interface Education {
  school: string;
  degree: string;
  major: string;
  start: string;
  end: string;
  gpa: string | number | null;
}

export interface ResumeJSON {
  basics: Basics;
  summary: string;
  skills: SkillGroup[];
  experience: Experience[];
  projects: Project[];
  education: Education[];
  certifications: string[];
  languages: string[];
  other: string[];
}

export interface Responsibility {
  text: string;
  basis: string;
}

export interface RequirementItem {
  id: string;
  text: string;
  category: string;
  basis: string;
}

export interface HardConstraint {
  id: string;
  text: string;
  type: string;
  basis: string;
}

export interface JdSignal {
  text: string;
  basis: string;
  confidence: string;
}

export interface JdAnalysis {
  title: string;
  company: string;
  seniority: string;
  domain: string;
  responsibilities: Responsibility[];
  must_have: RequirementItem[];
  nice_to_have: RequirementItem[];
  hard_constraints: HardConstraint[];
  keywords: string[];
  signals: JdSignal[];
}

export interface SubScore {
  id: string;
  score: number;
  rationale: string;
  evidence: string[];
}

export interface Blocker {
  requirement_id: string;
  text: string;
}

export interface Lens {
  score: number;
  verdict: string;
  subscores: SubScore[];
}

export interface ScreeningLens extends Lens {
  blockers: Blocker[];
}

export type CompetitivenessLens = Lens;

export interface MatchItem {
  requirement_id: string;
  requirement: string;
  resume_quote: string;
  resume_section: string;
  strength: string;
  why: string;
}

export interface Gap {
  id: string;
  requirement: string;
  severity: string;
  why_it_matters: string;
  interview_risk: string;
  ask_user: string;
  suggested_supplement_hint: string;
}

export interface MatchReport {
  screening: ScreeningLens;
  competitiveness: CompetitivenessLens;
  summary: string;
  matches: MatchItem[];
  gaps: Gap[];
}

export interface ChangeLogItem {
  section: string;
  before: string;
  after: string;
  reason: string;
  type: string;
}

export interface OptimizedResume {
  version: number;
  id?: string;
  resume: ResumeJSON;
  change_log: ChangeLogItem[];
  notes: string[];
}

export type FactCheckStatus = "supported" | "derived" | "unsupported";

export interface FactCheckClaim {
  claim: string;
  section: string;
  status: FactCheckStatus;
  evidence: string;
  note: string;
}

export interface FactCheckReport {
  claims: FactCheckClaim[];
  summary: Record<string, number>;
  repaired: boolean;
  acknowledged_at: string | null;
}

export interface PriorityGap {
  area: string;
  why: string;
  how: string;
}

export interface LikelyQuestion {
  question: string;
  why_asked: string;
  how_to_answer: string;
  evidence_to_prepare: string[];
}

export interface CapabilityItem {
  area: string;
  why: string;
  how_to_build: string;
  timeframe: string;
}

export interface InterviewPrep {
  priority_gaps: PriorityGap[];
  likely_questions: LikelyQuestion[];
  capability_plan: CapabilityItem[];
}

export interface NewExperience {
  company: string;
  title: string;
  start: string;
  end: string;
  bullets: string[];
}

export interface SupplementTarget {
  type: "existing" | "new_experience" | "project" | "skill";
  ref?: string | null;
  new_experience?: NewExperience | null;
}

export interface Supplement {
  gap_id: string;
  answer: string;
  target: SupplementTarget;
  confirmed_true: boolean;
}

export interface SupplementIn {
  gap_id?: string;
  answer: string;
  source?: string;
  target?: SupplementTarget;
  confirmed_true?: boolean;
}

export interface ResumeFile {
  json: ResumeJSON | null;
  parse_status: string;
  original_filename: string;
}

export interface JdFile {
  json: JdAnalysis | null;
  raw_text: string;
}

export interface SessionDetail extends SessionSummary {
  resume: ResumeFile | null;
  jd: JdFile | null;
  context: { text: string } | null;
  report: MatchReport | null;
  supplements: Supplement[];
  optimized: OptimizedResume | null;
  fact_check: FactCheckReport | null;
  interview_prep: InterviewPrep | null;
}

export interface SettingsPayload {
  base_url: string;
  api_key: string;
  model: string;
  temperature: number;
}

export interface LlmSettings {
  base_url: string;
  model: string;
  temperature: number;
  api_key_set: boolean;
  api_key_masked: string;
}

export interface TestConnectionResult {
  ok: boolean;
  model: string;
  latency_ms: number;
}
