export type Level = "debutant" | "intermediaire" | "avance";
export type CorrectionStyle = "discret" | "equilibre" | "exigeant";
export type Source = "ai" | "heuristic" | "demo" | "user";
export type InputMode = "clavier" | "dictee";
export type VocabStatus = "a_decouvrir" | "a_pratiquer" | "en_cours" | "maitrise";
export type ObservationType =
  | "repetition"
  | "formulation_vague"
  | "phrase_longue"
  | "structure"
  | "argument_peu_developpe"
  | "vocabulaire"
  | "expression_a_conserver"
  | "amelioration_observee";
export type ExerciseType =
  | "reformuler"
  | "expliquer_simplement"
  | "defendre_opinion"
  | "repondre_objection"
  | "developper_argument"
  | "reutiliser_mot"
  | "simulation";

export interface User {
  id: number;
  email: string;
  display_name: string;
  main_goal: string | null;
  level: Level;
  language: string;
  correction_style: CorrectionStyle;
  ai_consent: boolean;
  retention_days: number | null;
  is_demo: boolean;
  created_at: string;
}

export interface ServiceStatus {
  ai: { configured: boolean; provider: string; model: string | null };
  demo_enabled: boolean;
  privacy: { sent_to_ai_provider: string[]; never_sent: string[]; dictation_note: string; provider: string };
}

export interface Topic {
  id: string;
  title: string;
  category: string;
  category_label: string;
  brief: string;
}

export interface Message {
  id: number;
  role: "user" | "assistant";
  content: string;
  input_mode: InputMode;
  source: Source;
  created_at: string;
}

export interface VocabVariant {
  term: string;
  alternative: string;
  definition: string;
  example: string;
}

export interface Observation {
  id: number;
  session_id: number | null;
  excerpt: string;
  type: ObservationType;
  explanation: string;
  reformulation: string | null;
  vocabulary: VocabVariant[];
  exercise: string | null;
  source: Source;
  is_priority: boolean;
  bookmarked: boolean;
  created_at: string;
}

export interface SessionSummary {
  id: number;
  topic_title: string;
  topic_category: string;
  status: "active" | "ended";
  started_at: string;
  ended_at: string | null;
  active_seconds: number;
  analysis_status: "none" | "complete" | "heuristic_only" | "failed";
  is_demo: boolean;
  message_count: number;
}

export interface TextStats {
  user_messages: number;
  total_words: number;
  avg_words_per_message: number;
  lexical_variety: number | null;
  dictated_messages: number;
  notes: string[];
}

export interface SessionDetail extends SessionSummary {
  summary: string | null;
  strengths: string[];
  improvements: string[];
  recommended_exercises: { type: ExerciseType; instruction: string }[];
  follow_up_exercise: string | null;
  analysis_note: string | null;
  messages: Message[];
  observations: Observation[];
  vocabulary: VocabEntry[];
  text_stats: TextStats | null;
}

export interface Exchange {
  user_message: Message;
  coach_message: Message;
}

export interface VocabEntry {
  id: number;
  session_id: number | null;
  session_title: string | null;
  term: string;
  alternative: string | null;
  definition: string | null;
  example: string | null;
  status: VocabStatus;
  review_count: number;
  last_reviewed_at: string | null;
  next_review_at: string | null;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface Exercise {
  id: number;
  type: ExerciseType;
  title: string;
  prompt: string;
  rationale: string | null;
  status: "a_faire" | "termine";
  answer: string | null;
  feedback: {
    feedback: string;
    strength: string | null;
    suggestion: string;
    improved_version: string | null;
    score: number;
  } | null;
  feedback_source: Source | null;
  self_rating: number | null;
  is_demo: boolean;
  created_at: string;
  completed_at: string | null;
}

export interface CriterionSummary {
  key: string;
  label: string;
  count: number;
  recent_avg: number | null;
}

export interface ProgressPoint {
  date: string;
  score: number;
  context: string;
  context_kind: string;
  context_key: string;
  session_id: number | null;
  exercise_id: number | null;
  rationale: string | null;
}

export interface WeekActivity {
  week_start: string;
  sessions: number;
  minutes: number;
}

export interface Progress {
  disclaimer: string;
  criteria: CriterionSummary[];
  series: Record<string, ProgressPoint[]>;
  comparisons: {
    criterion: string;
    criterion_label: string;
    context: string;
    count: number;
    earlier_avg: number | null;
    recent_avg: number | null;
    delta: number | null;
  }[];
  min_points_for_trend: number;
  to_work: (CriterionSummary & { next_goal: string })[];
  activity: WeekActivity[];
}

export interface Dashboard {
  display_name: string;
  main_goal: string | null;
  is_demo: boolean;
  session_count: number;
  total_minutes: number;
  active_session_id: number | null;
  skills: CriterionSummary[];
  vocabulary: Record<VocabStatus, number>;
  to_review: VocabEntry[];
  due_count: number;
  latest_observations: Observation[];
  pending_exercises: number;
  activity: WeekActivity[];
}
