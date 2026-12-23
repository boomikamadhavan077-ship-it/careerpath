# Database Schema

Schema migrations live in `supabase/migrations/` and must be executed in numeric order (`0001` through `0005`).

## Versions
1. `0001_phase1_foundation.sql`: `profiles`, `user_preferences`, auto-profile signup trigger, RLS.
2. `0002_phase2_placement_core.sql`: Private buckets (`resumes`, `generated-documents`) + `resumes`, `job_descriptions`, `resume_analyses`, `linkedin_profiles`, `linkedin_content`, `interview_questions`, `mock_interviews`, `interview_attempts`, `daily_goals`, `activity_history`.
3. `0003_phase3_communication_gd.sql`: Private buckets (`audio-recordings`, `video-recordings`) + `speaking_challenges`, `speaking_attempts`, `speaking_feedback`, `gd_topics`, `gd_attempts`.
4. `0004_phase4_learning.sql`: `aptitude_categories`, `aptitude_topics`, `aptitude_questions`, `test_attempts`, `test_answers`, `programming_languages`, `learning_modules`, `user_module_progress`, `dsa_topics`, `dsa_progress`.
5. `0005_phase5_coding_sandbox.sql`: `coding_problems`, `coding_submissions`.

All user-owned tables enforce `auth.uid() = user_id` (or `id`) via Supabase RLS. Shared curriculum tables grant read-only `SELECT` to `authenticated` users.
