# CareerPath — Comprehensive Project Audit Report

**Audit Date:** 2026-12-22  
**Scope:** Complete read-only inspection of `frontend/`, `backend/`, `supabase/migrations/`, build configuration, dependencies, security posture, UI/UX, and test coverage.  
**Policy:** Zero source code was modified during this audit. All test/tool results below were directly executed and observed.

---

## 1. Executive Summary & Observed Baseline Checks

| Check | Command | Observed Result | Notes |
| :--- | :--- | :--- | :--- |
| Backend Automated Suite | `backend\.venv\Scripts\python.exe -m pytest -v` | **10 passed in 5.20s** (53 warnings) | Runs against in-memory SQLite + mocked Judge0 HTTP client; does **not** test live Supabase RLS or live FFmpeg/Whisper |
| Frontend TypeScript | `npm run typecheck` (`tsc --noEmit`) | **PASS (0 errors)** | Verified on Expo SDK 58 + TypeScript 6.0.3 |
| Frontend Dependency Audit | `npm audit --json` | **16 vulnerabilities** (`0 critical`, `12 high`, `4 moderate`, `0 low`) | Mostly transitive CLI/tooling packages |
| Python Security / Lint Tools | `pip list` in `backend\.venv` | **Not installed** | `ruff`, `bandit`, `pip-audit` are missing |
| Frontend Lint / Unit / E2E Tools | `frontend/package.json` | **Not configured** | No `jest`, `@testing-library/react-native`, `eslint`, or `maestro` |
| Live Device & Supabase Connection | `verify_supabase.py` (earlier run) + Metro build | **Postgres (29 tables) & 4 private buckets connected; Android bundle (1,624 modules) compiled** | End-to-end live phone UI flows (register -> all 9 modules -> delete) still require full QA execution |

---

## 2. Threat Model Summary

| Asset | Primary Threats | Current Mitigation | Identified Gaps |
| :--- | :--- | :--- | :--- |
| **User Accounts & JWTs** | Token theft, expired session reuse, weak password reset links, unauthorized deletion | Supabase Auth, `expo-secure-store`, FastAPI `verify_supabase_token` (HS256 + cached ES256 JWKS) | **H-01** reset deep-link token handling; **H-02** no re-auth before account deletion; **C-01** leaked dev credentials in chat history |
| **Private Resumes & Media** | Disguised executables, OOM via huge uploads, cross-user download, orphaned files on deletion | Magic-byte check for PDF/DOCX, `user_id/` path prefix, private buckets, short-lived signed URLs | **C-02** orphaned storage files on account deletion; **H-03** missing media magic-byte checks; **H-05** full `await file.read()` in RAM before size check |
| **PostgreSQL Records** | BOLA / IDOR, SQL injection, RLS bypass | SQLAlchemy parameterized queries, `user_id` filters, RLS on all user tables | **M-03** missing `topic_id` pre-check in GD (`500` on invalid FK); **M-07** live 2-user RLS test not yet executed |
| **AI & External LLMs** | Prompt injection via resume/JD, unconsented PII sharing, malformed LLM output | Explicit `ai_processing_consent` gate, rule-based fallbacks | **M-04** missing untrusted-document delimiters & output validation |
| **Code Execution** | RCE on main FastAPI server | Delegated strictly to external `JUDGE0_API_URL` (`503` when unconfigured) | Tested only via mock; live Judge0 sandbox limits need verification if enabled |

---

## 3. Audit Findings by Severity

### CRITICAL

- **C-01 — Exposed Project Credentials in Earlier Session Transcripts**
  - **Area:** Operational Security / Secrets Management
  - **Observation:** While `.gitignore` properly excludes `backend/.env` and `frontend/.env`, the database password and legacy `service_role` JWT appeared in user-pasted terminal output earlier in development.
  - **Impact:** Anyone with access to those logs could access the Supabase project with administrative privileges.
  - **Action Required:** Rotate the database password (`Project Settings -> Database`) and rotate legacy API keys (`Project Settings -> API Keys`) before production/Play Store release.

- **C-02 — Account Deletion Leaves Orphaned Private Files in Supabase Storage**
  - **Area:** Backend Privacy & Storage (`backend/app/api/routes/auth.py#L27-L63`)
  - **Observation:** `DELETE /api/v1/auth/account` deletes the `auth.users` record and `Profile` row (cascading Postgres rows), but never deletes the user's stored files in `resumes`, `audio-recordings`, `video-recordings`, or `generated-documents` buckets.
  - **Impact:** Personal resumes and voice/video recordings remain in cloud storage after account deletion, violating data deletion guarantees (Section 10 & GDPR/Play Store policy).

---

### HIGH

- **H-01 — Password Reset Deep Link Not Handled in Mobile Client**
  - **Area:** Frontend Authentication (`frontend/src/services/supabase.ts#L39`, `frontend/app/(auth)/reset-password.tsx`)
  - **Observation:** `detectSessionInUrl: false` is configured in `supabase.ts`, and `reset-password.tsx` calls `supabase.auth.updateUser({ password })` without parsing `access_token` / `refresh_token` / `code` from incoming `careerpath://reset-password` deep links via `expo-linking`.
  - **Impact:** Tapping the password reset email link on Android will not establish a recovery session, causing password reset to fail.

- **H-02 — Missing Re-Authentication for Account Deletion & No In-App Password Change / Privacy Policy Screen**
  - **Area:** Frontend & Backend Auth (`frontend/app/(tabs)/profile.tsx`, `backend/app/api/routes/auth.py`)
  - **Observation:** Account deletion requires only a confirmation dialog without password/session re-verification. There is no in-app "Change Password" form and no readable "Privacy Policy & Data Retention" modal/screen linked from Onboarding or Profile.

- **H-03 — Audio/Video Upload Validation Checks Extension Only (No Content/Magic-Byte Inspection)**
  - **Area:** Backend Upload Security (`backend/app/utils/file_validator.py#L53-L86`)
  - **Observation:** `validate_resume_upload` checks `%PDF-` and `PK\x03\x04` signatures, whereas `validate_media_upload` checks only file extension (`.m4a`, `.mp3`, `.wav`, `.webm`, `.ogg`, `.mp4`, `.mov`).
  - **Impact:** An attacker can upload arbitrary non-media content renamed to `.mp3` or `.mp4`.

- **H-04 — Communication Recording Playback & Video Capture Incomplete on Mobile**
  - **Area:** Frontend Module 4 (`frontend/app/modules/communication.tsx`, `frontend/src/services/modules.service.ts#L113`)
  - **Observation:** Backend `GET /api/v1/communication/attempts/{id}/media-url` and `communicationService.getMediaUrl` exist, **but `communication.tsx` has no "Play Recording" button or `useAudioPlayer` integration**. Additionally, in-app capture supports audio only (video relies on file picker upload).

- **H-05 — Missing Request Size Streaming Guard & Client Fetch Timeout**
  - **Area:** Backend DoS Resilience & Mobile Reliability (`backend/app/api/routes/resume.py#L31`, `communication.py#L109`, `frontend/src/services/apiClient.ts#L47`)
  - **Observation:** FastAPI calls `await file.read()` before checking size limits (buffering an arbitrarily large upload into 8 GB RAM first), has no global request-body size middleware, and mobile `fetch` has no `AbortController` timeout on slow/stalled connections.

- **H-06 — Missing Test Automation, Static Analysis, and CI/CD Pipeline**
  - **Area:** QA / DevSecOps
  - **Observation:**
    - Backend lacks `ruff`, `bandit`, and `pip-audit`.
    - Frontend lacks `jest`, `@testing-library/react-native`, and `eslint`.
    - No live 2-user (`User A` vs `User B`) Supabase RLS verification test exists against actual Postgres policies.
    - No `.github/workflows/` CI pipeline exists for automated tests, secret scanning, and SAST.

---

### MEDIUM

- **M-01 — Partially Wired Backend Features Missing in Mobile UI**
  - `resume.tsx`: No **Delete Resume** button in UI despite `resumeService.deleteResume` existing.
  - `interview.tsx`: `POST /interview/mock` and `POST /interview/mock/{id}/answer` are not exposed in UI (only standalone `project-practice` + question list).
  - `aptitude.tsx`: Hardcodes `time_taken_seconds: 90` on submit (`aptitude.tsx#L115`) instead of tracking a live quiz timer, and does not display `solved_examples` or test `history` (`GET /aptitude/history`).
  - `linkedin.tsx`: Draft cards do not allow editing `scheduled_date` or deleting drafts.
  - `communication.tsx`: Day chips slice `days.slice(0, 10)` instead of a scrollable 30-day selector.

- **M-02 — File Upload Fails on Web Preview Mode (`localhost:8081`)**
  - **Area:** Frontend Services (`frontend/src/services/modules.service.ts#L27`, `#L104`)
  - **Observation:** Appending `{ uri, name, type }` to `FormData` works on React Native Android, but browsers require the `File`/`Blob` object (`asset.file`) from `DocumentPickerAsset`. Also line 27 has redundant `fileName ? fileUri : ''`.

- **M-03 — Unchecked Foreign Key in GD Attempt Creation**
  - **Area:** Backend GD (`backend/app/services/gd_service.py#L105-L117`)
  - **Observation:** `create_gd_attempt` inserts `payload.topic_id` without verifying the `GDTopic` exists first, causing an unhandled SQL `IntegrityError` (`500`) on an invalid `topic_id` instead of `404`.

- **M-04 — AI Prompt Injection Delimiters & Output Bounds Missing**
  - **Area:** AI Security (`backend/app/services/llm_provider.py`, `resume_service.py#L229`)
  - **Observation:** Resume/JD data passed into optional external LLM prompts is not wrapped in explicit untrusted-content delimiters (`<untrusted_input>...</untrusted_input>`) with injection-resistance instructions, and LLM response length/characters are not validated before persistence.

- **M-05 — DSA Visualiser Coverage & Starter Question Bank Depth**
  - **Area:** Learning Modules (`frontend/app/modules/dsa.tsx`, `backend/app/services/*_service.py`)
  - **Observation:** All 13 DSA topics have concept, pseudocode, complexity, and progress tracking, but the interactive 2D visualiser currently animates 4 patterns (`Sort`, `Search`, `Stack`, `Queue`). Curriculum banks are starter sets (`8` interview questions, `5` aptitude topics, `6` programming modules, `2` coding problems).

- **M-06 — Optional Local Speech Binaries Not Installed on Host**
  - **Area:** Phase 3 Runtime Environment
  - **Observation:** `ffmpeg` is not installed on Windows `PATH` and `faster-whisper` / `language-tool-python` are not in `backend/requirements.txt`. Raw audio/video transcription without `transcript_override` will record `"failed"` with a diagnostic note until installed.

- **M-07 — End-to-End Live Supabase RLS & Physical Device Flow Not Yet Executed**
  - **Area:** Integration & Security QA
  - **Observation:** All 10 passing backend tests run against in-memory SQLite (`conftest.py`), which does not enforce PostgreSQL RLS policies. Live dual-user (`User A` vs `User B`) testing against Supabase Auth + RLS + Storage has not been executed yet.

- **M-08 — Android Production Release Configuration Incomplete**
  - **Area:** Release Readiness (`frontend/app.json`)
  - **Observation:** Missing explicit `icon` and `splash` image assets, explicit `android.permissions` (`["android.permission.RECORD_AUDIO"]` minimal set), and `versionCode`.

---

### LOW

- **L-01 — Dependency Hygiene & Vulnerabilities**
  - `frontend`: `npm audit` reports 12 high and 4 moderate vulnerabilities in transitive packages; `react-native-paper` (`^5.12.5`) requires `--legacy-peer-deps` alongside React 19.3.
  - `backend`: `python-multipart` / `PyJWT` / `fastapi` are up to date, but `pip-audit` has not been run.

- **L-02 — Production OpenAPI Docs Exposure**
  - `backend/app/main.py#L36-L37` exposes `/docs` and `/redoc` unconditionally even if `ENVIRONMENT=production`.

- **L-03 — Pytest Warning Noise**
  - `slowapi` emits 53 `asyncio.iscoroutinefunction` deprecation warnings on Python 3.14, and `pytest-asyncio` warns on unset `asyncio_default_fixture_loop_scope`.

- **L-04 — Accessibility & Touch Target Audit Needed**
  - Small `Chip` controls and icon actions lack explicit `accessibilityLabel`, `accessibilityRole`, and `hitSlop` across modules.

- **L-05 — Minor Code Duplication & Theme Consistency**
  - `frontend/src/services/apiClient.ts` duplicates response JSON parsing in `apiRequest` and `apiUpload`.
  - `frontend/app/modules/dsa.tsx` and `programming.tsx` duplicate `codeBox` styling with hardcoded `#0F172A18` rather than using `theme.colors.surfaceVariant`.

---

## 4. Unused / Unreferenced Inventory Check
- **Backend:** All 12 route modules in `backend/app/api/routes/` are mounted in `main.py` and exercised by tests.
- **Frontend:** All components in `frontend/src/components/common/` are used; **dead/unwired service methods** currently exist for `resumeService.deleteResume`, `communicationService.getMediaUrl`, and `GET /aptitude/history` / `POST /interview/mock`.
- **Workaround Scripts:** `backend/scripts/setup_env.py`, `backend/scripts/verify_supabase.py`, `backend/scripts/start_tunnel.py`, and `frontend/scripts/patch-metro-onedrive.js` are dev-environment utilities and should be documented clearly in `SETUP_GUIDE.md` (and excluded from production builds).

---

## 5. Proposed Remediation Order (Awaiting User Approval)

1. **Security & Data Integrity First (C-02, H-01, H-02, H-03, H-05, M-03, M-04, L-02):**
   - Storage cleanup on `delete_account`, re-auth / password-change & Privacy Policy screen, media magic-byte checks, upload streaming size cap & client `AbortController` timeouts, password-reset deep-link parsing, GD FK check, LLM prompt delimiters, and prod `/docs` toggle.
2. **Complete Missing UI Wiring & Web Compatibility (H-04, M-01, M-02, M-05, L-04, L-05):**
   - Wire `useAudioPlayer` + signed URL playback in `communication.tsx`, 30-day scrollable selector, Delete Resume button, Mock Interview session UI, live Aptitude timer + solved examples + history, LinkedIn schedule edit/delete, Web `FormData` upload fix, expanded DSA 2D visualiser modes, accessibility labels, and deduplicated `apiClient` / `codeBox` theme styles.
3. **Full Test Automation, Security Scans, Performance & Documentation (H-06, M-07, L-01, L-03):**
   - Install & run `ruff`, `bandit`, `pip-audit`, `eslint`, `jest` + `@testing-library/react-native`.
   - Write & execute negative/security/performance tests + live dual-user (`User A` vs `User B`) Supabase RLS test script.
   - Add GitHub Actions CI workflow (`.github/workflows/ci.yml`).
   - Produce `TEST_PLAN.md`, `TEST_CASES.md`, `TEST_EXECUTION_REPORT.md`, `BUG_REPORT.md`, and update `SECURITY.md` & `PROJECT_STATUS.md`.
4. **Production & Android Release Readiness (M-08, C-01):**
   - Minimal Android permissions, app icon & splash screen assets, `eas.json` production profile check, and final APK/AAB build instructions.

**Next Step:** Please review `PROJECT_AUDIT.md` and confirm if you approve proceeding with these fixes phase by phase!
