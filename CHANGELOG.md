# Changelog

## [1.0.0] - 2026-12-22 (Audit Remediation, Security Hardening & Release Readiness)
### Security & Backend
- Added private Supabase Storage cleanup (`resumes`, `audio-recordings`, `video-recordings`) and fail-closed `503` production guard to `DELETE /api/v1/auth/account`.
- Added chunked streaming upload size enforcement (`read_upload_with_limit`) and audio/video magic-byte signature validation (`_has_valid_audio_magic`, `_has_valid_video_magic`).
- Added global 2 MB JSON request-body size middleware and dynamic `ENVIRONMENT=production` OpenAPI (`/docs`, `/redoc`) disablement in `app/main.py`.
- Added `<untrusted_input>` prompt-injection delimiters, control-character sanitization, and output bounding in `llm_provider.py` and `resume_service.py`.
- Added `DELETE /api/v1/linkedin/content/{content_id}` and explicit `404` topic check in `create_gd_attempt`.

### Frontend & Release Configuration
- Handled password reset recovery deep links (`exchangeCodeForSession` / `setSession`) in `reset-password.tsx`.
- Added Change Password card, password re-authentication modal before account deletion, and Privacy & Data Controls screen (`app/modules/privacy.tsx`) linked from Onboarding and Profile.
- Added client `AbortController` timeouts + shared response parser in `apiClient.ts`, and fixed Web `FormData` file uploads across `resume.tsx` and `communication.tsx`.
- Wired Delete Resume, LinkedIn post scheduling/deletion, Mock Interview session UI, Communication signed-URL playback (`useAudioPlayer`) + 30-day scrollable selector, live Aptitude timer + solved examples + history, and Tree BFS / DP Table modes + shared `CodeBlock` in DSA/Programming.
- Generated release assets (`frontend/assets/icon.png`, `adaptive-icon.png`, `splash-icon.png`), configured minimal `RECORD_AUDIO` permission & `versionCode` in `app.json`, and added `.github/workflows/ci.yml`.

## [0.5.0] - 2026-12-18 (Phases 2–6 Completed)
- Initial completion of Phases 2–6 modules, `eas.json`, and baseline test suite.

## [0.1.0] - 2026-12-11 (Phase 1 — Foundation)
- Initial project structure, documentation, `0001_phase1_foundation.sql`, FastAPI auth/profile APIs, and Expo Auth/Onboarding/5-Tab UI.
