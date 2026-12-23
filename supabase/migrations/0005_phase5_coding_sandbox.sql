-- CareerPath Database Migration
-- Version: 0005_phase5_coding_sandbox
-- Description: Coding problems & isolated sandbox submissions tables + RLS.

CREATE TABLE IF NOT EXISTS public.coding_problems (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    title text NOT NULL,
    difficulty text NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
    role_tags jsonb NOT NULL DEFAULT '[]'::jsonb,
    problem_statement text NOT NULL,
    input_format text NOT NULL,
    output_format text NOT NULL,
    constraints text NOT NULL,
    starter_code jsonb NOT NULL DEFAULT '{}'::jsonb,
    example_test_cases jsonb NOT NULL DEFAULT '[]'::jsonb,
    explanation text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.coding_submissions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    problem_id uuid NOT NULL REFERENCES public.coding_problems(id) ON DELETE CASCADE,
    language text NOT NULL,
    source_code text NOT NULL,
    execution_status text NOT NULL DEFAULT 'queued',
    passed_count integer NOT NULL DEFAULT 0,
    total_count integer NOT NULL DEFAULT 0,
    stdout text NOT NULL DEFAULT '',
    stderr text NOT NULL DEFAULT '',
    execution_time_ms integer,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_coding_submissions_user_id ON public.coding_submissions(user_id);

ALTER TABLE public.coding_problems ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.coding_submissions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Auth read coding problems" ON public.coding_problems;
CREATE POLICY "Auth read coding problems" ON public.coding_problems FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "User owns coding submissions" ON public.coding_submissions;
CREATE POLICY "User owns coding submissions" ON public.coding_submissions FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
