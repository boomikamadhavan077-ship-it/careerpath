# Security Architecture & Controls

1. **Zero Secret Exposure in Mobile App:**
   - Only `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`, and `EXPO_PUBLIC_API_URL` are exposed to React Native.
   - `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `DATABASE_URL`, `JUDGE0_API_KEY`, and optional `LLM_API_KEY` are stored strictly in `backend/.env`.
   - Always rotate development credentials (`SUPABASE_JWT_SECRET`, DB password, `service_role` key) before any production Play Store release if shared in terminal logs during setup.
2. **Authentication, Password Lifecycle & Re-Authentication:**
   - Passwords are managed exclusively by Supabase Auth (never stored by FastAPI).
   - Mobile tokens are stored in `expo-secure-store` (Android Keystore-backed).
   - Password reset deep links (`careerpath://reset-password`) parse recovery `code` (`exchangeCodeForSession`) and hash/query `access_token` + `refresh_token` (`setSession`).
   - Account deletion requires password re-authentication in mobile UI and revokes private storage files, Postgres records, and the Supabase Auth account (`503` fail-closed in `ENVIRONMENT=production` if admin credentials are unconfigured).
   - In-app password updates re-verify the current password prior to calling `supabase.auth.updateUser`.
   - FastAPI validates the Supabase JWT signature (HS256 or cached JWKS ES256/RS256), audience, and expiry on every protected endpoint.
3. **Row Level Security & User Isolation:**
   - All user-owned tables enforce Supabase RLS (`auth.uid() = user_id`), verified by both SQLite isolation unit tests and live dual-user (`User A` vs `User B`) Supabase RLS testing (`backend/scripts/test_live_rls.py`).
   - FastAPI independently scopes every database query to the authenticated `user_id`.
4. **Private Storage & Upload Hardening:**
   - All 4 Supabase Storage buckets (`resumes`, `audio-recordings`, `video-recordings`, `generated-documents`) are private and user-folder-scoped (`{user_id}/{module}/...`) with short-lived signed URLs (`180s`).
   - Chunked streaming reader (`read_upload_with_limit`) enforces 5 MB / 25 MB / 50 MB limits before buffering full files in memory.
   - Magic-byte signature inspection validates both documents (`%PDF-`, `PK\x03\x04`) and audio/video uploads (`ID3`, MPEG, `RIFF`/`WAVE`, `OggS`, `ftyp`, EBML, `FLAC`).
   - Global HTTP middleware rejects non-multipart JSON payloads > 2 MB with `413`.
   - Account deletion removes all user storage objects before removing Postgres/Auth records.
5. **AI Prompt Injection Controls & Privacy Consent:**
   - Users explicitly opt in (`ai_processing_consent`) before documents or recordings can be routed to external AI APIs; Privacy & Data Controls screen (`app/modules/privacy.tsx`) is linked from Onboarding and Profile.
   - Untrusted user/resume/JD strings sent to optional LLM prompts are stripped of control characters, length-bounded (`sanitize_untrusted_text`), wrapped in `<untrusted_input>` delimiters, and LLM outputs are validated/bounded (`_validate_llm_output`).
6. **Isolated Code Execution & Production Hardening:**
   - Code execution never runs inside FastAPI; it strictly delegates to external `JUDGE0_API_URL` (`503` when unconfigured).
   - Interactive OpenAPI (`/docs`, `/redoc`) is automatically disabled when `ENVIRONMENT=production`.
   - Unhandled exceptions return generic `500` responses without stack traces or SQL details; `slowapi` enforces per-client rate limits.
