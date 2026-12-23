export interface ResumeFile {
  id: string;
  file_name: string;
  file_type: string;
  file_size_bytes: number;
  extracted_text: string;
  created_at: string;
}

export interface ResumeAnalysis {
  id: string;
  resume_id: string;
  jd_id: string;
  estimated_score: number;
  matching_skills: string[];
  missing_skills: string[];
  missing_keywords: string[];
  section_feedback: Record<string, string>;
  formatting_issues: string[];
  recommendations: string[];
  improved_draft_text: string;
  methodology_note: string;
  created_at: string;
  updated_at: string;
}

export interface LinkedInProfileData {
  id: string;
  headline: string;
  about_text: string;
  skills: string[];
  projects: string[];
  experiences: string[];
  completeness_score: number;
  checklist: { item: string; done: boolean }[];
  recommended_skills: string[];
  updated_at: string;
}

export interface LinkedInContentItem {
  id: string;
  content_type: string;
  title: string;
  generated_text: string;
  edited_text: string;
  scheduled_date: string | null;
  status: 'draft' | 'scheduled' | 'published';
  created_at: string;
}

export interface InterviewQuestionItem {
  id: string;
  category: string;
  role: string;
  company_tag: string | null;
  difficulty: string;
  question_text: string;
  model_answer: string;
  explanation: string;
  is_indicative: boolean;
}

export interface InterviewAttemptItem {
  id: string;
  custom_project_title: string | null;
  question_prompt: string;
  user_answer: string;
  star_breakdown: Record<string, boolean>;
  feedback: { word_count?: number; star_components_detected?: number; suggestions?: string[] };
  score: number;
  created_at: string;
}

export interface SpeakingChallengeDay {
  day_number: number;
  title: string;
  topic_prompt: string;
  target_vocabulary: string[];
  alternative_words: Record<string, string[]>;
  grammar_focus: string;
  sample_structure: string;
}

export interface SpeakingFeedback {
  id: string;
  attempt_id: string;
  transcript: string;
  wpm: number;
  filler_word_count: number;
  filler_words_detail: Record<string, number>;
  long_pauses_count: number;
  repeated_words: string[];
  sentence_completeness_score: number;
  grammar_issues: { matched: string; suggestion: string }[];
  sentence_improvements: string[];
  clarity_note: string;
  recommendations: string[];
  suggested_task: string;
  limitations_disclaimer: string;
}

export interface SpeakingAttemptItem {
  id: string;
  day_number: number;
  attempt_number: number;
  media_type: string;
  duration_seconds: number;
  processing_status: 'pending' | 'processing' | 'completed' | 'failed';
  created_at: string;
  feedback: SpeakingFeedback | null;
  comparison_with_previous: Record<string, number> | null;
}

export interface GDTopicItem {
  id: string;
  category: string;
  difficulty: string;
  title: string;
  explanation: string;
  for_points: string[];
  against_points: string[];
  supporting_points: string[];
  counterarguments: string[];
  opening_examples: string[];
  conclusion_examples: string[];
}

export interface AptitudeCategory {
  id: string;
  slug: string;
  name: string;
  description: string;
}

export interface AptitudeTopic {
  id: string;
  category_id: string;
  slug: string;
  title: string;
  concept_explanation: string;
  important_formulas: string[];
  solved_examples: { question: string; solution: string }[];
  cheat_sheet_summary: string;
  tutorial_links: { title: string; url: string }[];
}

export interface AptitudeQuestion {
  id: string;
  topic_id: string;
  company_tag: string | null;
  difficulty: string;
  question_text: string;
  options: string[];
  is_indicative: boolean;
}

export interface AptitudeSubmitResult {
  attempt_id: string;
  score: number;
  total_questions: number;
  percentage: number;
  results: {
    question_id: string;
    selected_option_index: number;
    correct_option_index: number;
    is_correct: boolean;
    step_by_step_solution: string;
  }[];
}

export interface ProgrammingLanguageItem {
  id: string;
  slug: string;
  name: string;
  description: string;
}

export interface LearningModuleItem {
  id: string;
  language_id: string;
  title: string;
  role_tags: string[];
  concept_explanation: string;
  syntax_summary: string;
  source_code: string;
  line_by_line_explanation: string[];
  expected_output: string;
  exercises: string[];
  common_mistakes: string[];
  interview_questions: string[];
  is_completed: boolean;
}

export interface DSATopicItem {
  id: string;
  slug: string;
  title: string;
  category: string;
  concept_explanation: string;
  pseudocode: string;
  code_examples: Record<string, string>;
  time_complexity: string;
  space_complexity: string;
  practice_questions: string[];
  status: 'not_started' | 'in_progress' | 'completed';
  notes: string;
}

export interface CodingProblemItem {
  id: string;
  slug: string;
  title: string;
  difficulty: string;
  role_tags: string[];
  problem_statement: string;
  input_format: string;
  output_format: string;
  constraints: string;
  starter_code: Record<string, string>;
  example_test_cases: { stdin: string; expected_stdout: string }[];
  explanation: string;
}

export interface CodingSubmissionItem {
  id: string;
  problem_id: string;
  language: string;
  execution_status: string;
  passed_count: number;
  total_count: number;
  stdout: string;
  stderr: string;
  execution_time_ms: number | null;
  created_at: string;
}

export interface DashboardSummary {
  streak_days: number;
  total_activities: number;
  monthly_active_minutes: number;
  weekly_minutes: { date: string; minutes: number }[];
  metrics: {
    resume_analyses: number;
    interview_attempts: number;
    communication_days_practised: number;
    communication_attempts: number;
    gd_attempts: number;
    aptitude_tests_taken: number;
    aptitude_avg_percent: number;
    lessons_completed: number;
    dsa_topics_completed: number;
    coding_problems_solved: number;
  };
  today_goals: {
    id: string;
    goal_date: string;
    target_minutes: number;
    completed_minutes: number;
    goal_title: string;
    is_completed: boolean;
  }[];
  recent_activity: {
    id: string;
    module: string;
    action: string;
    score: number | null;
    duration_seconds: number;
    created_at: string;
  }[];
  recommended_next_steps: {
    title: string;
    module: string;
    reason: string;
    priority: 'High' | 'Medium';
  }[];
}
