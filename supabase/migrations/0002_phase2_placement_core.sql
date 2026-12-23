-- CareerPath Database Migration
-- Version: 0002_phase2_placement_core
-- Description: Resume Analyser, LinkedIn Profile Improvement, Interview Prep, and Progress backbone tables + RLS + Storage buckets.

-- 1. Storage buckets (private by default)
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES
    ('resumes', 'resumes', false, 5242880, ARRAY['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']),
    ('generated-documents', 'generated-documents', false, 5242880, ARRAY['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'])
ON CONFLICT (id) DO NOTHING;

-- Storage RLS for resumes & generated-documents (user folder isolation)
DROP POLICY IF EXISTS "Users manage own resume files" ON storage.objects;
CREATE POLICY "Users manage own resume files"
    ON storage.objects FOR ALL
    TO authenticated
    USING (bucket_id IN ('resumes', 'generated-documents') AND (storage.foldername(name))[1] = auth.uid()::text)
    WITH CHECK (bucket_id IN ('resumes', 'generated-documents') AND (storage.foldername(name))[1] = auth.uid()::text);

-- 2. Resumes & Job Descriptions & Analyses
CREATE TABLE IF NOT EXISTS public.resumes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    file_name text NOT NULL,
    storage_path text NOT NULL,
    file_type text NOT NULL CHECK (file_type IN ('pdf', 'docx')),
    file_size_bytes integer NOT NULL CHECK (file_size_bytes > 0 AND file_size_bytes <= 5242880),
    extracted_text text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_resumes_user_id ON public.resumes(user_id);
DROP TRIGGER IF EXISTS trg_resumes_updated_at ON public.resumes;
CREATE TRIGGER trg_resumes_updated_at BEFORE UPDATE ON public.resumes FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.job_descriptions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    title text NOT NULL,
    company text,
    raw_text text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_job_descriptions_user_id ON public.job_descriptions(user_id);
DROP TRIGGER IF EXISTS trg_job_descriptions_updated_at ON public.job_descriptions;
CREATE TRIGGER trg_job_descriptions_updated_at BEFORE UPDATE ON public.job_descriptions FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.resume_analyses (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    resume_id uuid NOT NULL REFERENCES public.resumes(id) ON DELETE CASCADE,
    jd_id uuid NOT NULL REFERENCES public.job_descriptions(id) ON DELETE CASCADE,
    estimated_score integer NOT NULL CHECK (estimated_score >= 0 AND estimated_score <= 100),
    matching_skills jsonb NOT NULL DEFAULT '[]'::jsonb,
    missing_skills jsonb NOT NULL DEFAULT '[]'::jsonb,
    missing_keywords jsonb NOT NULL DEFAULT '[]'::jsonb,
    section_feedback jsonb NOT NULL DEFAULT '{}'::jsonb,
    formatting_issues jsonb NOT NULL DEFAULT '[]'::jsonb,
    recommendations jsonb NOT NULL DEFAULT '[]'::jsonb,
    improved_draft_text text NOT NULL DEFAULT '',
    methodology_note text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_resume_analyses_user_id ON public.resume_analyses(user_id);
DROP TRIGGER IF EXISTS trg_resume_analyses_updated_at ON public.resume_analyses;
CREATE TRIGGER trg_resume_analyses_updated_at BEFORE UPDATE ON public.resume_analyses FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. LinkedIn Profile & Content
CREATE TABLE IF NOT EXISTS public.linkedin_profiles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL UNIQUE REFERENCES public.profiles(id) ON DELETE CASCADE,
    headline text NOT NULL DEFAULT '',
    about_text text NOT NULL DEFAULT '',
    skills jsonb NOT NULL DEFAULT '[]'::jsonb,
    projects jsonb NOT NULL DEFAULT '[]'::jsonb,
    experiences jsonb NOT NULL DEFAULT '[]'::jsonb,
    completeness_score integer NOT NULL DEFAULT 0 CHECK (completeness_score >= 0 AND completeness_score <= 100),
    checklist jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
DROP TRIGGER IF EXISTS trg_linkedin_profiles_updated_at ON public.linkedin_profiles;
CREATE TRIGGER trg_linkedin_profiles_updated_at BEFORE UPDATE ON public.linkedin_profiles FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.linkedin_content (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    linkedin_profile_id uuid REFERENCES public.linkedin_profiles(id) ON DELETE SET NULL,
    content_type text NOT NULL CHECK (content_type IN ('headline', 'about', 'project', 'experience', 'post_project', 'post_achievement')),
    title text NOT NULL DEFAULT '',
    generated_text text NOT NULL,
    edited_text text NOT NULL,
    scheduled_date date,
    status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'scheduled', 'published')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_linkedin_content_user_id ON public.linkedin_content(user_id);
DROP TRIGGER IF EXISTS trg_linkedin_content_updated_at ON public.linkedin_content;
CREATE TRIGGER trg_linkedin_content_updated_at BEFORE UPDATE ON public.linkedin_content FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 4. Interview Preparation
CREATE TABLE IF NOT EXISTS public.interview_questions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    category text NOT NULL CHECK (category IN ('HR', 'Technical', 'Company-Specific', 'Project-Based', 'Self-Introduction', 'Behavioural', 'Situational')),
    role text NOT NULL,
    company_tag text,
    difficulty text NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
    question_text text NOT NULL,
    model_answer text NOT NULL,
    explanation text NOT NULL,
    is_indicative boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_interview_questions_cat_role ON public.interview_questions(category, role);

CREATE TABLE IF NOT EXISTS public.mock_interviews (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    role text NOT NULL,
    category text NOT NULL,
    difficulty text NOT NULL,
    status text NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed')),
    overall_score integer CHECK (overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 100)),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_mock_interviews_user_id ON public.mock_interviews(user_id);
DROP TRIGGER IF EXISTS trg_mock_interviews_updated_at ON public.mock_interviews;
CREATE TRIGGER trg_mock_interviews_updated_at BEFORE UPDATE ON public.mock_interviews FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.interview_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    mock_interview_id uuid REFERENCES public.mock_interviews(id) ON DELETE CASCADE,
    question_id uuid REFERENCES public.interview_questions(id) ON DELETE SET NULL,
    custom_project_title text,
    question_prompt text NOT NULL,
    user_answer text NOT NULL,
    star_breakdown jsonb NOT NULL DEFAULT '{}'::jsonb,
    feedback jsonb NOT NULL DEFAULT '{}'::jsonb,
    score integer NOT NULL DEFAULT 0 CHECK (score >= 0 AND score <= 100),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_interview_attempts_user_id ON public.interview_attempts(user_id);

-- 5. Real Progress Backbone
CREATE TABLE IF NOT EXISTS public.daily_goals (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    goal_date date NOT NULL,
    target_minutes integer NOT NULL DEFAULT 60,
    completed_minutes integer NOT NULL DEFAULT 0,
    goal_title text NOT NULL,
    is_completed boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_daily_goals_user_date ON public.daily_goals(user_id, goal_date);
DROP TRIGGER IF EXISTS trg_daily_goals_updated_at ON public.daily_goals;
CREATE TRIGGER trg_daily_goals_updated_at BEFORE UPDATE ON public.daily_goals FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.activity_history (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    module text NOT NULL,
    action text NOT NULL,
    reference_id uuid,
    score integer,
    duration_seconds integer NOT NULL DEFAULT 0,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_activity_history_user_created ON public.activity_history(user_id, created_at DESC);

-- 6. RLS Policies
ALTER TABLE public.resumes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.job_descriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.resume_analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.linkedin_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.linkedin_content ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.interview_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mock_interviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.interview_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.daily_goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.activity_history ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "User owns rows" ON public.resumes;
CREATE POLICY "User owns rows" ON public.resumes FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.job_descriptions;
CREATE POLICY "User owns rows" ON public.job_descriptions FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.resume_analyses;
CREATE POLICY "User owns rows" ON public.resume_analyses FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.linkedin_profiles;
CREATE POLICY "User owns rows" ON public.linkedin_profiles FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.linkedin_content;
CREATE POLICY "User owns rows" ON public.linkedin_content FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.mock_interviews;
CREATE POLICY "User owns rows" ON public.mock_interviews FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.interview_attempts;
CREATE POLICY "User owns rows" ON public.interview_attempts FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.daily_goals;
CREATE POLICY "User owns rows" ON public.daily_goals FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns rows" ON public.activity_history;
CREATE POLICY "User owns rows" ON public.activity_history FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Authenticated users read interview questions" ON public.interview_questions;
CREATE POLICY "Authenticated users read interview questions"
    ON public.interview_questions FOR SELECT
    TO authenticated
    USING (true);
