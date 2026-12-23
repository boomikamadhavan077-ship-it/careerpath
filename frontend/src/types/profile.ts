export type SkillLevel = 'Beginner' | 'Intermediate' | 'Advanced';
export type ThemePreference = 'light' | 'dark' | 'system';

export interface UserPreferences {
  id: string;
  user_id: string;
  target_job_role: string;
  preferred_language: string;
  skill_level: SkillLevel;
  daily_prep_minutes: number;
  target_companies: string[];
  theme_preference: ThemePreference;
  created_at: string;
  updated_at: string;
}

export interface RecommendedPathItem {
  title: string;
  module: string;
  reason: string;
  priority: 'High' | 'Medium';
}

export interface UserProfile {
  id: string;
  full_name: string;
  email: string;
  education_level: string | null;
  degree: string | null;
  department: string | null;
  college_name: string | null;
  graduation_year: number | null;
  onboarding_completed: boolean;
  ai_processing_consent: boolean;
  consent_updated_at: string | null;
  created_at: string;
  updated_at: string;
  preferences: UserPreferences | null;
  recommended_paths: RecommendedPathItem[];
}

export interface OnboardingPayload {
  full_name: string;
  email?: string;
  education_level: string;
  degree: string;
  department: string;
  college_name?: string | null;
  graduation_year: number;
  target_job_role: string;
  preferred_language: string;
  skill_level: SkillLevel;
  daily_prep_minutes: number;
  target_companies: string[];
  theme_preference: ThemePreference;
  ai_processing_consent: boolean;
}

export type ProfileUpdatePayload = Partial<
  Omit<OnboardingPayload, 'email' | 'ai_processing_consent'>
>;
