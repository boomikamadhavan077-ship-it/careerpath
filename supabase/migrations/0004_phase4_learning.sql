-- CareerPath Database Migration
-- Version: 0004_phase4_learning
-- Description: Aptitude Prep, Programming Learning, and DSA Visual Learning tables + RLS.

CREATE TABLE IF NOT EXISTS public.aptitude_categories (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    name text NOT NULL,
    description text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.aptitude_topics (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    category_id uuid NOT NULL REFERENCES public.aptitude_categories(id) ON DELETE CASCADE,
    slug text NOT NULL UNIQUE,
    title text NOT NULL,
    concept_explanation text NOT NULL,
    important_formulas jsonb NOT NULL DEFAULT '[]'::jsonb,
    solved_examples jsonb NOT NULL DEFAULT '[]'::jsonb,
    cheat_sheet_summary text NOT NULL DEFAULT '',
    tutorial_links jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.aptitude_questions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    topic_id uuid NOT NULL REFERENCES public.aptitude_topics(id) ON DELETE CASCADE,
    company_tag text,
    difficulty text NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
    question_text text NOT NULL,
    options jsonb NOT NULL,
    correct_option_index integer NOT NULL,
    step_by_step_solution text NOT NULL,
    is_indicative boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.test_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    topic_id uuid REFERENCES public.aptitude_topics(id) ON DELETE SET NULL,
    company_tag text,
    score integer NOT NULL,
    total_questions integer NOT NULL,
    time_taken_seconds integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_test_attempts_user_id ON public.test_attempts(user_id);

CREATE TABLE IF NOT EXISTS public.test_answers (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    attempt_id uuid NOT NULL REFERENCES public.test_attempts(id) ON DELETE CASCADE,
    question_id uuid NOT NULL REFERENCES public.aptitude_questions(id) ON DELETE CASCADE,
    selected_option_index integer NOT NULL,
    is_correct boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.programming_languages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    name text NOT NULL,
    description text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.learning_modules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    language_id uuid NOT NULL REFERENCES public.programming_languages(id) ON DELETE CASCADE,
    title text NOT NULL,
    role_tags jsonb NOT NULL DEFAULT '[]'::jsonb,
    concept_explanation text NOT NULL,
    syntax_summary text NOT NULL,
    source_code text NOT NULL,
    line_by_line_explanation jsonb NOT NULL DEFAULT '[]'::jsonb,
    expected_output text NOT NULL,
    exercises jsonb NOT NULL DEFAULT '[]'::jsonb,
    common_mistakes jsonb NOT NULL DEFAULT '[]'::jsonb,
    interview_questions jsonb NOT NULL DEFAULT '[]'::jsonb,
    order_index integer NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.user_module_progress (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    module_id uuid NOT NULL REFERENCES public.learning_modules(id) ON DELETE CASCADE,
    is_completed boolean NOT NULL DEFAULT true,
    completed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (user_id, module_id)
);

CREATE TABLE IF NOT EXISTS public.dsa_topics (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    title text NOT NULL,
    category text NOT NULL,
    concept_explanation text NOT NULL,
    pseudocode text NOT NULL,
    code_examples jsonb NOT NULL DEFAULT '{}'::jsonb,
    time_complexity text NOT NULL,
    space_complexity text NOT NULL,
    practice_questions jsonb NOT NULL DEFAULT '[]'::jsonb,
    order_index integer NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.dsa_progress (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    topic_id uuid NOT NULL REFERENCES public.dsa_topics(id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'in_progress' CHECK (status IN ('not_started', 'in_progress', 'completed')),
    notes text NOT NULL DEFAULT '',
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (user_id, topic_id)
);

ALTER TABLE public.aptitude_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.aptitude_topics ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.aptitude_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.test_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.test_answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.programming_languages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.learning_modules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_module_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dsa_topics ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dsa_progress ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Auth read curriculum" ON public.aptitude_categories;
CREATE POLICY "Auth read curriculum" ON public.aptitude_categories FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Auth read curriculum" ON public.aptitude_topics;
CREATE POLICY "Auth read curriculum" ON public.aptitude_topics FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Auth read curriculum" ON public.aptitude_questions;
CREATE POLICY "Auth read curriculum" ON public.aptitude_questions FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Auth read curriculum" ON public.programming_languages;
CREATE POLICY "Auth read curriculum" ON public.programming_languages FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Auth read curriculum" ON public.learning_modules;
CREATE POLICY "Auth read curriculum" ON public.learning_modules FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Auth read curriculum" ON public.dsa_topics;
CREATE POLICY "Auth read curriculum" ON public.dsa_topics FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "User owns learning progress" ON public.test_attempts;
CREATE POLICY "User owns learning progress" ON public.test_attempts FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns learning progress" ON public.test_answers;
CREATE POLICY "User owns learning progress" ON public.test_answers FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns learning progress" ON public.user_module_progress;
CREATE POLICY "User owns learning progress" ON public.user_module_progress FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns learning progress" ON public.dsa_progress;
CREATE POLICY "User owns learning progress" ON public.dsa_progress FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
