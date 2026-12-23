-- CareerPath Database Migration
-- Version: 0003_phase3_communication_gd
-- Description: 30-Day Communication Challenge, Audio/Video Attempts, Speech Feedback, and GD Practice tables + RLS.

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES
    ('audio-recordings', 'audio-recordings', false, 26214400, ARRAY['audio/mpeg', 'audio/mp4', 'audio/x-m4a', 'audio/wav', 'audio/webm']),
    ('video-recordings', 'video-recordings', false, 52428800, ARRAY['video/mp4', 'video/quicktime', 'video/webm'])
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "Users manage own media recordings" ON storage.objects;
CREATE POLICY "Users manage own media recordings"
    ON storage.objects FOR ALL
    TO authenticated
    USING (bucket_id IN ('audio-recordings', 'video-recordings') AND (storage.foldername(name))[1] = auth.uid()::text)
    WITH CHECK (bucket_id IN ('audio-recordings', 'video-recordings') AND (storage.foldername(name))[1] = auth.uid()::text);

CREATE TABLE IF NOT EXISTS public.speaking_challenges (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    day_number integer NOT NULL UNIQUE CHECK (day_number >= 1 AND day_number <= 30),
    title text NOT NULL,
    topic_prompt text NOT NULL,
    target_vocabulary jsonb NOT NULL DEFAULT '[]'::jsonb,
    alternative_words jsonb NOT NULL DEFAULT '{}'::jsonb,
    grammar_focus text NOT NULL,
    sample_structure text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.speaking_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    day_number integer NOT NULL CHECK (day_number >= 1 AND day_number <= 30),
    attempt_number integer NOT NULL DEFAULT 1,
    media_type text NOT NULL CHECK (media_type IN ('audio', 'video')),
    storage_path text NOT NULL,
    duration_seconds integer NOT NULL DEFAULT 0,
    processing_status text NOT NULL DEFAULT 'pending' CHECK (processing_status IN ('pending', 'processing', 'completed', 'failed')),
    retention_days integer NOT NULL DEFAULT 90,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_speaking_attempts_user_day ON public.speaking_attempts(user_id, day_number);
DROP TRIGGER IF EXISTS trg_speaking_attempts_updated_at ON public.speaking_attempts;
CREATE TRIGGER trg_speaking_attempts_updated_at BEFORE UPDATE ON public.speaking_attempts FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TABLE IF NOT EXISTS public.speaking_feedback (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    attempt_id uuid NOT NULL UNIQUE REFERENCES public.speaking_attempts(id) ON DELETE CASCADE,
    transcript text NOT NULL DEFAULT '',
    wpm numeric(6,2) NOT NULL DEFAULT 0,
    filler_word_count integer NOT NULL DEFAULT 0,
    filler_words_detail jsonb NOT NULL DEFAULT '{}'::jsonb,
    long_pauses_count integer NOT NULL DEFAULT 0,
    repeated_words jsonb NOT NULL DEFAULT '[]'::jsonb,
    sentence_completeness_score integer NOT NULL DEFAULT 0,
    grammar_issues jsonb NOT NULL DEFAULT '[]'::jsonb,
    sentence_improvements jsonb NOT NULL DEFAULT '[]'::jsonb,
    clarity_note text NOT NULL DEFAULT '',
    recommendations jsonb NOT NULL DEFAULT '[]'::jsonb,
    suggested_task text NOT NULL DEFAULT '',
    limitations_disclaimer text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_speaking_feedback_user_id ON public.speaking_feedback(user_id);

CREATE TABLE IF NOT EXISTS public.gd_topics (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    category text NOT NULL CHECK (category IN ('Technology', 'Artificial Intelligence', 'Education', 'Business', 'Environment', 'Society', 'Current affairs', 'Employment', 'Economy')),
    difficulty text NOT NULL CHECK (difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
    title text NOT NULL,
    explanation text NOT NULL,
    for_points jsonb NOT NULL DEFAULT '[]'::jsonb,
    against_points jsonb NOT NULL DEFAULT '[]'::jsonb,
    supporting_points jsonb NOT NULL DEFAULT '[]'::jsonb,
    counterarguments jsonb NOT NULL DEFAULT '[]'::jsonb,
    opening_examples jsonb NOT NULL DEFAULT '[]'::jsonb,
    conclusion_examples jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.gd_attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    topic_id uuid NOT NULL REFERENCES public.gd_topics(id) ON DELETE CASCADE,
    stance text NOT NULL CHECK (stance IN ('For', 'Against', 'Balanced')),
    duration_seconds integer NOT NULL DEFAULT 0,
    self_eval_checklist jsonb NOT NULL DEFAULT '{}'::jsonb,
    notes text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_gd_attempts_user_id ON public.gd_attempts(user_id);

ALTER TABLE public.speaking_challenges ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.speaking_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.speaking_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.gd_topics ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.gd_attempts ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Authenticated users read speaking challenges" ON public.speaking_challenges;
CREATE POLICY "Authenticated users read speaking challenges" ON public.speaking_challenges FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "Authenticated users read gd topics" ON public.gd_topics;
CREATE POLICY "Authenticated users read gd topics" ON public.gd_topics FOR SELECT TO authenticated USING (true);

DROP POLICY IF EXISTS "User owns speaking attempts" ON public.speaking_attempts;
CREATE POLICY "User owns speaking attempts" ON public.speaking_attempts FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns speaking feedback" ON public.speaking_feedback;
CREATE POLICY "User owns speaking feedback" ON public.speaking_feedback FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "User owns gd attempts" ON public.gd_attempts;
CREATE POLICY "User owns gd attempts" ON public.gd_attempts FOR ALL TO authenticated USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
